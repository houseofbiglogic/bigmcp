# -*- coding: utf-8 -*-
from odoo import fields, models
from odoo.exceptions import UserError
from odoo.tools import format_date, format_datetime, html2plaintext

# Kartta gösterilen son mesaj ve bekleyen aktivite sayısı. Alan değişikliği gibi metinsiz mesajlar atlandığı için
# mesajlar daha geniş bir kümeden seçilir.
MAX_MESSAGES = 5
MAX_ACTIVITIES = 10
SEARCHED_MESSAGES = 30
# Uzun e-postaların kartta gösterilen uzunluğu.
MAX_MESSAGE_CHARS = 600
# Yeni aktivite formunda sorulan mail.activity alanları.
ACTIVITY_FIELDS = ('activity_type_id', 'summary', 'date_deadline', 'user_id')


class McpChatter(models.AbstractModel):
    """Karttaki "Notes" ekranı: kaydın son mesajları ve bekleyen aktiviteleri; not yazma, aktivite planlama ve tamamlama.

    Kaydın mesaj geçmişinden okunan alan değişikliklerini de burası verir (_history); onlar kartta değil, asistana
    metin olarak gösterilir.

    Yazılan notlar iç nottur, müşteriye ya da takipçilere e-posta olarak gitmez. bigmcp mail modülüne bağımlı değildir;
    bağlantı yalnızca mesajları olan modellerin kartında görünür. Ekran kartın içeriğinin yerine geçer, "Back" kartı
    sunucuya gelmeden geri getirir (cancel_edit, a2ui_app/src/main.js).
    """
    _name = 'mcp.chatter'
    _description = 'MCP Record Notes'

    def _is_available(self, record):
        """Kaydın modelinde mesaj geçmişi (chatter) olup olmadığını ve kullanıcının onu görebildiğini döndürür."""
        field = record._fields.get('message_ids')
        return (field is not None and field.type == 'one2many' and field.comodel_name == 'mail.message'
                and record._has_field_access(field, 'read') and field.comodel_name not in self.env['mcp.server']._blocked_models())

    def _has_activities(self, record):
        """Kayda aktivite planlanıp planlanamayacağını döndürür."""
        field = record._fields.get('activity_ids')
        return (field is not None and field.type == 'one2many' and field.comodel_name == 'mail.activity'
                and record._has_field_access(field, 'read') and field.comodel_name not in self.env['mcp.server']._blocked_models())

    def _check_available(self, record):
        """Mesajı olmayan modelde çağrılan not araçlarını açıklayıcı bir hatayla reddeder."""
        if not self._is_available(record):
            raise UserError(self.env._("Records of model %s have no notes.", record._name))

    # ------------------------------------------------------------------
    # Araçların çağırdığı işlemler
    # ------------------------------------------------------------------
    def _history(self, record, field_name, limit):
        """Kaydın alan değişikliklerini en yeniden eskiye döndürür (record_history aracı).

        Odoo eski ve yeni değerleri mail.tracking.value'da tutar ve bu modeli yalnızca sistem yöneticisine açar; kaydın
        mesaj geçmişinde ise herkese gösterir. Burada da o ekranın denetimleri uygulanır: kullanıcı kaydı, mesajı ve
        değişen alanı okuyabilmelidir. 'tracked_fields' geçmişi tutulan alanlardır; asistan "hiç değişmemiş" ile "geçmişi
        tutulmuyor"u onunla ayırır. 'field_name' verilirse yalnızca o alanın değişiklikleri döner.
        """
        if not self._is_available(record):
            raise UserError(self.env._("Odoo keeps no change history for model %s.", record._name))
        record.check_access('read')
        domain = [('mail_message_id.model', '=', record._name), ('mail_message_id.res_id', '=', record.id)]
        if field_name:
            domain.append(('field_id.name', '=', field_name))
        # sudo: model yalnızca sistem yöneticisine açıktır; okunabilecek satırlar hemen altta süzülür.
        values = self.env['mcp.server']._model('mail.tracking.value').sudo().search(domain, order='id desc')
        readable = values.mail_message_id.sudo(False)._filtered_access('read').sudo()
        values = values.filtered(lambda value: value.mail_message_id in readable)._filter_has_field_access(self.env)
        values = record._track_filter_for_display(values)
        shown = values[:limit]
        formatted = {item['id']: item for item in shown._tracking_value_format()}
        return {
            'record': record.display_name,
            'tracked_fields': sorted(record._track_get_fields()),
            'total': len(values),
            'changes': [{
                'date': value.mail_message_id.date,
                'user': value.mail_message_id.author_id.name or value.mail_message_id.email_from or '',
                'field': value.field_id.name or '',
                'label': formatted[value.id]['fieldInfo']['changedField'],
                'old': formatted[value.id]['oldValue'],
                'new': formatted[value.id]['newValue'],
            } for value in shown],
        }

    def _add_note(self, record, text):
        """Kayda kullanıcının adıyla iç not ekler ve asistana gidecek metni döndürür."""
        self._check_available(record)
        text = text.strip()
        if not text:
            raise UserError(self.env._("Write a note first."))
        record.message_post(body=text, message_type='comment', subtype_xmlid='mail.mt_note')
        return f"The user added an internal note to {record._name} {record.id} ({record.display_name}): {text}"

    def _schedule_activity(self, record, form):
        """Formdaki bilgilerle kayda aktivite planlar ve asistana gidecek metni döndürür."""
        if not self._has_activities(record):
            raise UserError(self.env._("Activities cannot be scheduled on records of model %s.", record._name))
        Activity = self.env['mcp.server']._model('mail.activity')
        values = self.env['mcp.form']._parse_form(Activity, {name: form.get(name) for name in ACTIVITY_FIELDS})
        if not values['activity_type_id']:
            raise UserError(self.env._("Please fill in: %s", self.env['mcp.form']._labels(Activity, ['activity_type_id'])))
        activity = record.activity_schedule(
            activity_type_id=values['activity_type_id'], summary=values['summary'] or '',
            date_deadline=fields.Date.to_date(values['date_deadline']), user_id=values['user_id'] or self.env.uid, automated=False)
        return (f"The user scheduled an activity on {record._name} {record.id} ({record.display_name}): "
                f"{activity.activity_type_id.name}, due {activity.date_deadline}, for {activity.user_id.name}.")

    def _complete_activity(self, record, activity_id):
        """Kaydın bir aktivitesini tamamlandı olarak işaretler ve asistana gidecek metni döndürür."""
        activity = self.env['mcp.server']._model('mail.activity').browse(activity_id).exists()
        if not activity or activity.res_model != record._name or activity.res_id != record.id or not activity.active:
            raise UserError(self.env._("This activity is already done or no longer exists."))
        name = activity.summary or activity.activity_type_id.name
        activity.action_feedback()
        return f"The user marked the activity '{name}' of {record._name} {record.id} ({record.display_name}) as done."

    # ------------------------------------------------------------------
    # A2UI mesajları
    # ------------------------------------------------------------------
    def _messages(self, record):
        """Kartın içeriğini notlar ve aktivitelerle değiştiren A2UI mesajlarını üretir.

        Not ve aktivite formları salt okunur MCP kullanıcısına gösterilmez. Formların değerleri her çizimde boşalır.
        """
        self._check_available(record)
        A2ui = self.env['mcp.a2ui']
        card = A2ui._card_id(record)
        path = f"/notes/{card}"
        prefix = f"{card}_notes"
        target = {"model": record._name, "res_id": record.id}
        can_write = not self.env['mcp.server']._is_readonly_user()
        children = [f"{prefix}_title"]
        components = [{"id": f"{prefix}_title", "component": "Text", "variant": "h4",
                       "text": self.env._("Notes: %s", record.display_name)}]
        data = {"text": ""}

        def add(name, **component):
            """Bileşeni ekler ve ekranın sıradaki parçası yapar."""
            components.append({"id": f"{prefix}.{name}", **component})
            children.append(f"{prefix}.{name}")

        def add_button(name, label, event, context, variant=None):
            """Yazısıyla birlikte, verilen olayı gönderen bir buton ekler."""
            components.append({"id": f"{prefix}.{name}_label", "component": "Text", "text": label})
            add(name, component="Button", child=f"{prefix}.{name}_label", **({"variant": variant} if variant else {}),
                action={"event": {"name": event, "context": context}})

        items = self._message_items(record)
        if items:
            add("messages", component="FieldList", items=items)
        else:
            add("messages", component="Text", variant="caption", text=self.env._("No notes yet."))
        if can_write:
            add("text", component="TextField", label=self.env._("Internal note"), variant="longText", value={"path": f"{path}/text"})
            add_button("save", self.env._("Add note"), "add_note", {**target, "text": {"path": f"{path}/text"}}, "primary")
        if self._has_activities(record):
            add("activities", component="Text", variant="h5", text=self.env._("Planned activities"))
            activities = record.activity_ids[:MAX_ACTIVITIES]
            for activity in activities:
                label = " · ".join(filter(None, [
                    activity.summary or activity.activity_type_id.name, format_date(self.env, activity.date_deadline), activity.user_id.name]))
                row = f"activity{activity.id}"
                components.append({"id": f"{prefix}.{row}_text", "component": "Text", "text": label, "weight": 1})
                parts = [f"{prefix}.{row}_text"]
                if can_write:
                    components.append({"id": f"{prefix}.{row}_done", "component": "Link", "label": self.env._("Mark as done"), "action": {
                        "event": {"name": "complete_activity", "context": {**target, "activity_id": activity.id}}}})
                    parts.append(f"{prefix}.{row}_done")
                add(row, component="Row", align="center", children=parts)
            if not activities:
                add("no_activities", component="Text", variant="caption", text=self.env._("Nothing is planned."))
            if can_write:
                data["activity"] = self._add_activity_form(record, path, add)
                add_button("plan", self.env._("Schedule activity"), "schedule_activity", {**target, "form": {"path": f"{path}/activity"}})
        add("error", component="ErrorText", text={"path": f"/errors/{card}"})
        add_button("back", self.env._("Back"), "cancel_edit", {"card": card})
        components += [
            {"id": prefix, "component": "Column", "children": children},
            {"id": card, "component": "Card", "child": prefix},
        ]
        return [
            A2ui._data_message(path, data),
            A2ui._data_message(f"/errors/{card}", ""),
            A2ui._components_message(components),
        ]

    def _message_items(self, record):
        """Kaydın son mesajlarını FieldList satırları olarak döndürür: yazan ve tarih, yanında mesajın düz metni."""
        items = []
        for message in record.message_ids[:SEARCHED_MESSAGES]:
            text = html2plaintext(message.body or '').strip()
            if not text:
                continue
            if len(text) > MAX_MESSAGE_CHARS:
                text = f"{text[:MAX_MESSAGE_CHARS]}…"
            # Yazanın adı, kullanıcı o kişinin kaydını okuyamasa da Odoo'nun mesaj geçmişinde olduğu gibi gösterilir.
            author = message.author_id.sudo().name or message.email_from or ''
            items.append({"label": f"{author}\n{format_datetime(self.env, message.date)}", "value": text})
            if len(items) == MAX_MESSAGES:
                break
        return items

    def _add_activity_form(self, record, path, add):
        """Yeni aktivite formunun alanlarını 'add' ile ekrana ekler ve başlangıç değerlerini döndürür.

        Aktivite türleri, genel olanlar ile yalnızca bu modele ait olanlardır. Sorumlu başta kullanıcının kendisidir.
        """
        Form = self.env['mcp.form']
        Activity = self.env['mcp.server']._model('mail.activity')
        domains = {
            'activity_type_id': [['res_model', 'in', [False, record._name]]],
            'user_id': [['share', '=', False]],
        }
        draft = Activity.new({'date_deadline': fields.Date.context_today(self), 'user_id': self.env.uid})
        form = {}
        for name in ACTIVITY_FIELDS:
            field = Activity._fields[name]
            form[name] = Form._to_input(draft, name) if name in ('date_deadline', 'user_id') else Form._empty_input(field)
            add(f"new_{name}", **Form._field_component(field, form[name], f"{path}/activity", domains.get(name), required=name != 'summary'))
        return form
