# -*- coding: utf-8 -*-
import re
import uuid
from datetime import datetime

import pytz

from odoo import fields, models
from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tools import html2plaintext, plaintext2html

from .mcp_a2ui import A2UI_CATALOG_ID, A2UI_VERSION, SURFACE_ID

# Formda gösterilebilen alan türleri. Dosyalar formda yoktur. Satırlar (one2many) yalnızca karttan düzenlerken bulunur
# (mcp.line.form); yeni kayıt formunda asistan onları değer olarak verir.
NUMBER_TYPES = frozenset({'integer', 'float', 'monetary'})
CHOICE_TYPES = frozenset({'selection', 'many2one', 'many2many'})
FORM_TYPES = NUMBER_TYPES | CHOICE_TYPES | {'char', 'text', 'html', 'boolean', 'date', 'datetime'}
# Bir ilişki alanının forma gömülen seçenek sayısı sınırı. Daha kalabalık modellerde (ör. müşteriler) seçenekler
# gömülmez, kullanıcı yazdıkça search_choices aracıyla Odoo'da aranır.
MAX_OPTIONS = 500
# Bundan uzun seçenek listelerinde arama kutusu gösterilir.
FILTER_MIN_OPTIONS = 10
# Yazdıkça arayan seçim kutusunda bir seferde gösterilen kayıt sayısı; kullanıcı daha çok harf yazarak daraltır.
MAX_SEARCH_RESULTS = 20


class McpForm(models.Model):
    """Sohbet içindeki formlar (yeni kayıt ve karttan düzenleme) ve kaydedilmiş yeni kayıt formlarının listesi.

    Karttaki "Edit" bağlantısı edit_record aracıyla kartı forma çevirir (_open_edit), formun Kaydet butonu save_record
    aracıyla değişen alanları yazar (_save_edit). Yeni kayıtta ise create_with_form aracı formu açar (_open), formun Kaydet butonu submit_form aracıyla kaydı oluşturur
    (_submit). Formun ekranı, kartlar gibi, A2UI mesajlarıyla kurulur ve aynı iframe uygulamasında çizilir. Alanları
    giriş bileşenine çeviren ve geri okuyan yöntemleri satır düzenleme (mcp.line.form), Odoo pencereleri (mcp.wizard)
    ve aktivite formu (mcp.chatter) da kullanır.

    Veritabanında yalnızca kaydedilmiş formlar durur: hangi form (form_id) hangi kaydı oluşturdu. Kullanıcı
    sohbeti ertesi gün yeniden açtığında Claude aynı formu tekrar çizer; bu liste olmasa Kaydet'e ikinci kez
    basmak aynı kaydı ikinci kez oluştururdu. Yeni satır ekleyen düzenlemeler ve Odoo pencereleri de aynı nedenle
    burada iz bırakır; onlarda kayıt, kartı açık olan kayıttır. Satırları yalnızca kod, sudo ile yazar.
    """
    _name = 'mcp.form'
    _description = 'MCP Saved Form'
    _rec_name = 'form_id'

    form_id = fields.Char(string="Form ID", required=True, readonly=True)
    model = fields.Char(string="Model", required=True, readonly=True)
    res_id = fields.Integer(string="Record ID", required=True, readonly=True)

    _form_id_uniq = models.Constraint('unique(form_id)', "This form has already been saved.")

    # ------------------------------------------------------------------
    # Araçların çağırdığı işlemler
    # ------------------------------------------------------------------
    def _open(self, Model, values, names, form_id=None):
        """Yeni kayıt formunu hazırlar; (asistana gidecek özet, A2UI mesajları) ikilisini döndürür.

        'values' asistanın bildiği değerler, 'names' kullanıcıya sorulacak alanlardır. Formda sırasıyla bilinen
        değerler, boş kalan zorunlu alanlar ve sorulan alanlar bulunur; kullanıcı hepsini değiştirebilir. Formda
        gösterilemeyen değerler (ör. sipariş satırları) taşınır ve formda yalnızca adları yazar.
        'form_id' yalnızca iframe'in yinelediği çağrıda gelir (bkz. a2ui_app/src/main.js); form bu arada
        kaydedilmişse yeniden form değil, oluşan kaydın kartı döner.
        """
        record = form_id and self._saved_record(form_id)
        if record:
            return ({'form_id': form_id, 'status': "already saved", 'model': record._name, 'id': record.id},
                    [self._create_surface(), *self._saved_messages(record)])
        self._check_names(Model, values, names)
        shown = [name for name, value in values.items() if self._can_ask(Model, name) and self._is_editable(Model._fields[name], value)]
        required = self._required_names(Model, values)
        defaults = Model.default_get([*required, *names])
        shown = list(dict.fromkeys([*shown, *(name for name in required if not defaults.get(name)), *names]))
        if not shown:
            raise UserError(self.env._("There is nothing to ask: name the fields the user has to fill in."))
        hidden = {name: value for name, value in values.items() if name not in shown}
        # Yeni (kaydedilmemiş) kayıt yalnızca biçim çevirmek içindir: kimlik, x2many komutu ve tarih metni gibi farklı
        # yazımları ORM tek biçime getirir, geçersiz değeri de burada reddeder.
        known = {name: value for name, value in {**defaults, **values}.items() if name in shown}
        draft = Model.new(known)
        form = {name: self._to_input(draft, name) if name in known else self._empty_input(Model._fields[name])
                for name in shown}
        form_id = form_id or str(uuid.uuid4())
        summary = {
            'form_id': form_id,
            'status': "The form is offered to the user. Nothing exists in Odoo until the user presses Save, so do not say "
                      "the record was created. If your client does not display embedded views, ask for the fields in the "
                      "chat and use create_records instead.",
            'fields': {name: Model._fields[name]._description_string(self.env) for name in shown},
        }
        return summary, self._form_messages(Model, form_id, form, hidden)

    def _submit(self, Model, form_id, form, hidden):
        """Doldurulmuş formdan kaydı oluşturur; (asistana gidecek metin, A2UI mesajları) ikilisini döndürür.

        Kayıt, kullanıcının kendi yetkileriyle ve modelin bütün kurallarıyla oluşur. Aynı form daha önce
        kaydedilmişse ikinci kayıt oluşturulmaz, ilkinin kartı döner. Mesajlar formu kaydın kartıyla değiştirir.
        """
        record = self._saved_record(form_id)
        if record:
            text = f"This form was already saved earlier as {record._name} {record.id} ({record.display_name}); no second record was created."
            return text, self._saved_messages(record)
        self._check_names(Model, hidden, form)
        record = Model.create({**hidden, **self._form_values(Model, form)})
        self._mark_saved(form_id, record)
        text = f"The user saved the form: {record._name} {record.id} ({record.display_name}) was created."
        return text, self._saved_messages(record)

    def _open_edit(self, record):
        """Kaydın kartını, değiştirilebilen alanların formuna çeviren A2UI mesajlarını döndürür.

        Kayıtları kullanıcıya ya da MCP'ye kapalı olan ilişki alanları (_can_list) sorulmaz, formda yalnızca adları
        yazar. Kartta gösterilen satırlar (ör. sipariş satırları) da değiştirilebiliyorsa formda yer alır (mcp.line.form).
        Formla birlikte alanların açılıştaki değerleri de gönderilir ('original'); _save_edit neyin değiştiğini ve arada
        başkasının bir şey değiştirip değiştirmediğini onlardan anlar.
        """
        A2ui = self.env['mcp.a2ui']
        LineForm = self.env['mcp.line.form']
        layout = A2ui._layout(record._name)
        names = A2ui._editable_names(record, layout)
        skipped = [name for name in names if not self._can_list(record._fields[name])]
        form = {name: self._to_input(record, name) for name in names if name not in skipped}
        editors = {}
        for name, node in LineForm._editable_lines(record, layout).items():
            form[name], editors[name] = LineForm._editor(record, name, node, f"/edit/{A2ui._card_id(record)}/form")
        if not form:
            raise UserError(self.env._("Nothing can be changed here. Open the record in Odoo instead."))
        return self._edit_messages(record, form, skipped, editors)

    def _save_edit(self, record, form, original, form_id=None):
        """Düzenleme formunda değişen alanları ve satırları kayda yazar; (asistana gidecek metin, A2UI mesajları) ikilisini döndürür.

        Hangi değişikliklerin yazılacağına _changed_values (alanlar) ve mcp.line.form._commands (satırlar) karar verir;
        hepsi tek bir write ile yazılır. Form yeniden gönderilirse alanlar zaten yeni değerde olduğundan ikinci bir
        yazma olmaz. Eklenen satırlar ise ikinci kez eklenirdi; bu yüzden satır ekleyen form kaydedildi olarak
        işaretlenir ve 'form_id' ile tanınır.
        """
        A2ui = self.env['mcp.a2ui']
        LineForm = self.env['mcp.line.form']
        layout = A2ui._layout(record._name)
        if form_id and self._saved_record(form_id):
            return f"This edit form of {record._name} {record.id} was already saved earlier; nothing was written again.", A2ui._record_messages(record)
        lines = {name: rows for name, rows in form.items() if name in layout['lines']}
        self._check_names(record, form, ())
        values = self._changed_values(
            record, {name: value for name, value in form.items() if name not in lines}, original,
            A2ui._editable_names(record, layout))
        nodes = LineForm._editable_lines(record, layout) if lines else {}
        adds_lines = False
        for name, rows in lines.items():
            if rows == original.get(name):
                continue
            if name not in nodes:
                raise UserError(self.env._("These fields can no longer be changed: %s", self._labels(record, [name])))
            commands = LineForm._commands(record, name, nodes[name], rows, original.get(name) or [])
            if commands:
                values[name] = commands
                adds_lines |= any(command[0] == Command.CREATE for command in commands)
        if values:
            record.write(values)
            if adds_lines and form_id:
                self._mark_saved(form_id, record)
            text = f"The user edited {record._name} {record.id} ({record.display_name}) in its card. Changed fields: {', '.join(values)}."
        else:
            text = f"The user closed the edit form of {record._name} {record.id} ({record.display_name}) without changes."
        return text, A2ui._record_messages(record)

    def _changed_values(self, record, form, original, editable):
        """Formda değiştirilen alanları write() sözlüğü olarak döndürür; 'record' bir kayıt ya da bir satırdır.

        Yalnızca kullanıcının değiştirdiği alanlar alınır; böylece form açıkken başkasının diğer alanlarda yaptığı
        değişiklikler korunur. Aynı alanı başkası da değiştirdiyse hata verilir ve hiçbir şey yazılmaz. Kayıt form
        açıkken kilitlenmiş olabilir (ör. sipariş onaylandı); bu yüzden alanların hâlâ değiştirilebilir olduğu
        ('editable') burada yeniden denetlenir.
        """
        changed = {name: value for name, value in form.items() if self._differs(value, original.get(name))}
        locked = [name for name in changed if name not in editable]
        if locked:
            raise UserError(self.env._("These fields can no longer be changed: %s", self._labels(record, locked)))
        values = self._parse_form(record, changed)
        current = {name: self._to_input(record, name) for name in changed}
        # Zaten istenen değerde olan alanlar elenir. Yazım değil değer karşılaştırılır: "1.000,25" ile "1000,25" aynıdır.
        values = {name: value for name, value in values.items() if self._differs(changed[name], current[name])
                  and value != self._from_input(record._fields[name], current[name])}
        conflicts = [name for name in values if self._differs(current[name], original.get(name))]
        if conflicts:
            raise UserError(self.env._(
                "Someone else changed these fields in the meantime, so nothing was saved: %s. "
                "Cancel and press Edit again to see the current values.", self._labels(record, conflicts)))
        return {name: False if value is None else value for name, value in values.items()}

    def _mark_saved(self, form_id, record):
        """Formun kaydedildiğini ve hangi kayda ait olduğunu yazar; aynı form ikinci kez çalıştırılmaz (_saved_record)."""
        self.sudo().create({'form_id': form_id, 'model': record._name, 'res_id': record.id})

    @staticmethod
    def _differs(value, other):
        """İki ekran değerinin farklı olup olmadığını döndürür; seçim listelerinde sıra önemsizdir."""
        if isinstance(value, list) and isinstance(other, list):
            return sorted(value) != sorted(other)
        return value != other

    def _labels(self, Model, names):
        """Alanların etiketlerini, hata mesajlarında kullanılmak üzere virgülle birleştirir."""
        return ", ".join(Model._fields[name]._description_string(self.env) for name in names)

    def _saved_record(self, form_id):
        """Bu formla oluşturulmuş kaydı, form henüz kaydedilmemişse None döndürür.

        Yalnızca kullanıcının kendi kaydettiği formlara bakılır. Kayıt sonradan silinmişse hata verir: eski
        formdan yeni bir kayıt oluşturmak yerine kullanıcının yeni bir form istemesi beklenir.
        """
        saved = self.sudo().search([('form_id', '=', form_id), ('create_uid', '=', self.env.uid)], limit=1)
        if not saved:
            return None
        record = self.env[saved.model].browse(saved.res_id).exists()
        if not record:
            raise UserError(self.env._("This form was already saved, and the record it created has been deleted since. Open a new form."))
        return record

    # ------------------------------------------------------------------
    # Alan seçimi
    # ------------------------------------------------------------------
    def _can_ask(self, Model, name):
        """Alanın formda kullanıcıya sorulup sorulamayacağını döndürür: türü uygun, yazılabilir ve kullanıcıya açık olmalıdır."""
        field = Model._fields[name]
        return field.type in FORM_TYPES and not field.readonly and name != 'id' and Model._has_field_access(field, 'write')

    @staticmethod
    def _is_editable(field, value):
        """Asistanın verdiği değerin formda kayıpsız gösterilip gösterilemeyeceğini döndürür.

        Biçimli metin (html) düz metin kutusunda biçimini yitirir, kaydıyla birlikte oluşturulacak many2many
        öğelerinin ise henüz kimliği yoktur. Böyle değerler forma girmeden olduğu gibi taşınır.
        """
        creates = field.type == 'many2many' and any(isinstance(item, (list, tuple)) and item[0] == Command.CREATE for item in value or [])
        return field.type != 'html' and not creates

    def _check_names(self, Model, values, names):
        """Modelde olmayan alan adlarını ve formda sorulamayacak alanları ('names') tek bir hatada bildirir."""
        unknown = [name for name in {**values, **dict.fromkeys(names)} if name not in Model._fields]
        if unknown:
            raise UserError(self.env._(
                "Model %(model)s has no such fields: %(names)s", model=Model._name, names=", ".join(unknown)))
        refused = [name for name in names if not self._can_ask(Model, name)]
        if refused:
            raise UserError(self.env._(
                "These fields cannot be asked in a form (read-only, lines or files): %s", ", ".join(refused)))

    def _required_names(self, Model, values):
        """Değeri verilmemiş zorunlu alanları döndürür; form onlar olmadan kaydedilemeyeceği için kendiliğinden eklenir.

        Hesaplanan alanları Odoo doldurur, _inherits bağlantılarının üst kaydını da Odoo oluşturur; evet/hayır alanı
        ise hiçbir zaman boş kalmaz. Bunlar sorulmaz.
        """
        return [name for name, field in Model._fields.items()
                if field.required and field.store and not field.compute and field.type != 'boolean'
                and name not in values and name not in Model._inherits.values() and self._can_ask(Model, name)]

    def _candidates(self, field, domain=None):
        """İlişki alanında seçilebilecek kayıtları, MAX_OPTIONS'tan fazlaysa None döndürür.

        Kullanıcının okuyabildiği ve 'domain'e uyan kayıtlardır. 'domain' verilmezse alanın sabit domain'i uygulanır;
        metin olarak yazılmış domain'ler yalnızca Odoo ekranında çalıştığı için o durumda dikkate alınmaz.
        """
        records = self.env['mcp.server']._model(field.comodel_name).search(
            field.get_comodel_domain(self.env[field.model_name]) if domain is None else domain, limit=MAX_OPTIONS + 1)
        return None if len(records) > MAX_OPTIONS else records

    def _can_list(self, field):
        """Alanın seçeneklerinin kullanıcıya gösterilip gösterilemeyeceğini döndürür; ilişki dışındaki alanlarda hep True'dur."""
        if field.type not in ('many2one', 'many2many'):
            return True
        return (field.comodel_name not in self.env['mcp.server']._blocked_models()
                and self.env[field.comodel_name].has_access('read'))

    def _options(self, field, selected, domain=None):
        """Seçim ya da ilişki alanının seçeneklerini [{'label', 'value'}] olarak döndürür; değerler metindir.

        İlişki alanında _candidates kayıtları listelenir, seçili kayıtlar en üsttedir. Kayıt sayısı MAX_OPTIONS'ı
        aşarsa None döner; o alan, yazdıkça arayan bileşenle sorulur (_field_component).
        """
        if field.type == 'selection':
            return [{"label": label, "value": str(value)} for value, label in field._description_selection(self.env)]
        records = self._candidates(field, domain)
        return None if records is None else self._record_options(self._selected_records(field, selected) | records)

    def _selected_records(self, field, selected):
        """Bir ilişki alanının ekran değerindeki kimlikleri kayıtlara çevirir."""
        return self.env['mcp.server']._model(field.comodel_name).browse([int(value) for value in selected])

    @staticmethod
    def _record_options(records):
        """Kayıtları seçenek biçiminde döndürür: görünen ad ve metin olarak kimlik."""
        return [{"label": record.display_name or '', "value": str(record.id)} for record in records]

    def _search_choices(self, Model, domain, text, key):
        """Kullanıcının seçim kutusuna yazdığı metne uyan kayıtları kutuya gönderen A2UI mesajlarını döndürür.

        Kalabalık modellerin seçenekleri forma gömülmez, RecordPicker ve LineEditor bileşenleri bu yolla arar. 'key',
        aramanın sonucunun yazılacağı /choices altındaki yerdir. Arama, Odoo'nun kendi seçim kutusundaki gibi
        name_search ile ve kullanıcının yetkileriyle yapılır.
        """
        options = [{"label": label, "value": str(res_id)}
                   for res_id, label in Model.name_search(text, domain, limit=MAX_SEARCH_RESULTS)]
        return [self.env['mcp.a2ui']._data_message(f"/choices/{key}", options)]

    def _search_properties(self, key, model, domain):
        """Arayan bileşenlerin (RecordPicker, LineEditor) ortak özellikleri: yazılan metin, bulunan seçenekler ve arama olayı."""
        return {
            "query": {"path": f"/search/{key}"},
            "choices": {"path": f"/choices/{key}"},
            "search": {"event": {"name": "search_choices", "context": {
                "key": key, "model": model, "domain": domain, "text": {"path": f"/search/{key}/text"}}}},
        }

    # ------------------------------------------------------------------
    # Form değerleri: ORM değeri <-> ekran bileşeninin değeri
    # ------------------------------------------------------------------
    @staticmethod
    def _empty_input(field):
        """Boş bir alanın ekran bileşenindeki değeri: seçeneklerde boş liste, evet/hayır'da False, diğerlerinde boş metin."""
        return [] if field.type in CHOICE_TYPES else False if field.type == 'boolean' else ''

    def _to_input(self, draft, name):
        """Bilinen bir değeri ekran bileşeninin beklediği biçime çevirir; tersini _from_input yapar.

        Seçenekler metin listesidir. Tarih-saat, kullanıcının saat dilimine çevrilir. Sayılar kullanıcının ondalık
        ayracıyla, binlik ayraç olmadan yazılır.
        """
        field, value = draft._fields[name], draft[name]
        if field.type in ('many2one', 'many2many'):
            return [str(res_id) for res_id in value.ids]
        if field.type in NUMBER_TYPES:
            return f"{value:.15g}".replace('.', self._separators()[0])
        if not value:
            return self._empty_input(field)
        if field.type == 'selection':
            return [str(value)]
        if field.type == 'date':
            return fields.Date.to_string(value)
        if field.type == 'datetime':
            return fields.Datetime.context_timestamp(draft, value).strftime('%Y-%m-%dT%H:%M:%S')
        if field.type == 'html':
            return html2plaintext(value)
        return value

    def _form_values(self, Model, form):
        """Formdan gelen değerleri create() sözlüğüne çevirir.

        Boş alanlar sözlüğe konmaz ki Odoo'nun hesapladığı değerler geçerli olsun; varsayılan değeri olan bir alan
        boşaltılmışsa False yazılır, yoksa kullanıcının sildiği varsayılan geri gelirdi.
        """
        values = self._parse_form(Model, form)
        defaults = Model.default_get([name for name, value in values.items() if value is None])
        return {name: False if value is None else value for name, value in values.items()
                if value is not None or defaults.get(name)}

    def _parse_form(self, Model, form):
        """Formdaki değerleri ORM değerlerine çevirir, boş alanlar None olur; boş zorunlu alanları tek bir hatada sayar."""
        values = {name: self._from_input(Model._fields[name], value) for name, value in form.items()}
        missing = [name for name, value in values.items() if value is None and Model._fields[name].required]
        if missing:
            raise UserError(self.env._("Please fill in: %s", self._labels(Model, missing)))
        return values

    def _from_input(self, field, value):
        """Ekran bileşeninin değerini ORM değerine çevirir; boş değer için None döndürür.

        Tarih-saat, kullanıcının saat diliminden UTC'ye çevrilir. Tarihi silinmiş bir tarih-saat kutusu yalnızca
        saati ("T14:30:00") gönderir; bu da boş sayılır.
        """
        if field.type == 'boolean':
            return bool(value)
        if isinstance(value, str):
            value = value.strip()
        if not value:
            return None
        if field.type == 'many2many':
            return [Command.set([int(res_id) for res_id in value])]
        if field.type == 'many2one':
            return int(value[0])
        if field.type == 'selection':
            return value[0]
        if field.type in NUMBER_TYPES:
            return self._parse_number(field, value)
        if field.type == 'datetime':
            if value.startswith('T'):
                return None
            return self.env.tz.localize(datetime.fromisoformat(value)).astimezone(pytz.utc).replace(tzinfo=None)
        if field.type == 'html':
            return plaintext2html(value)
        return value

    def _separators(self):
        """Kullanıcının dilindeki (ondalık ayracı, binlik ayracı) ikilisini döndürür."""
        lang = self.env['res.lang']._get_data(code=self.env.lang or 'en_US')
        return lang.decimal_point or '.', lang.thousands_sep or ''

    def _parse_number(self, field, text):
        """Kullanıcının yazdığı sayıyı çevirir; anlaşılmayan yazımı tahmin etmez, hata verir.

        Kullanıcının dilindeki yazım ("1.250,50") geçerlidir. Binlik gruplarına uymayan tek bir ayraç ise ondalık
        sayılır: Türkçede "12.5" yazan kullanıcı 125'i değil 12,5'i kasteder.
        """
        decimal, thousands = self._separators()
        text = text.replace(' ', '')
        local = rf"-?(\d+|\d{{1,3}}({re.escape(thousands)}\d{{3}})+)({re.escape(decimal)}\d+)?"
        if re.fullmatch(local, text):
            number = float(text.replace(thousands, '').replace(decimal, '.'))
        elif re.fullmatch(r"-?\d+[.,]\d+", text):
            number = float(text.replace(',', '.'))
        else:
            number = None
        if number is None or (field.type == 'integer' and not number.is_integer()):
            raise UserError(self.env._(
                "%(label)s: '%(value)s' is not a valid number.", label=field._description_string(self.env), value=text))
        return int(number) if field.type == 'integer' else number

    # ------------------------------------------------------------------
    # A2UI mesajları
    # ------------------------------------------------------------------
    @staticmethod
    def _create_surface():
        """Boş ekranı açan A2UI mesajı; her ilk çizim bununla başlar."""
        return {"version": A2UI_VERSION, "createSurface": {"surfaceId": SURFACE_ID, "catalogId": A2UI_CATALOG_ID}}

    def _form_messages(self, Model, form_id, form, hidden):
        """Formun ilk çizimi için gereken A2UI mesajlarını üretir: başlık, alanlar ve Kaydet butonu.

        Alanlar veri modelindeki /form/<alan> yollarına bağlıdır; kullanıcı yazdıkça değerler orada güncellenir.
        Kaydet'in olayı submit_form aracının adını ve argümanlarını taşır: iframe tıklamada formun o anki
        değerleriyle aracı çağırır. Formda gösterilemeyen değerler (/hidden) aynı yolla geri gelir.
        """
        children = ["title"]
        components = [{"id": "title", "component": "Text", "variant": "h3",
                       "text": self.env._("New: %s", self.env['ir.model']._get(Model._name).name)}]
        for index, name in enumerate(form):
            components.append({"id": f"f{index}", **self._field_component(Model._fields[name], form[name], "/form")})
            children.append(f"f{index}")
        if hidden:
            labels = self._labels(Model, hidden)
            components.append({"id": "hidden", "component": "Text", "variant": "caption",
                               "text": self.env._("Also filled in by the assistant: %s", labels)})
            children.append("hidden")
        components += [
            {"id": "save_label", "component": "Text", "text": self.env._("Save")},
            {"id": "save", "component": "Button", "child": "save_label", "variant": "primary",
             "action": {"event": {"name": "submit_form", "context": {
                 "model": Model._name, "form_id": form_id, "form": {"path": "/form"}, "hidden": {"path": "/hidden"}}}}},
            {"id": "form_column", "component": "Column", "children": [*children, "save"]},
            {"id": "form", "component": "Card", "child": "form_column"},
            {"id": "root", "component": "Column", "children": ["form"]},
        ]
        return [
            self._create_surface(),
            {"version": A2UI_VERSION, "updateComponents": {"surfaceId": SURFACE_ID, "components": components}},
            {"version": A2UI_VERSION, "updateDataModel": {
                "surfaceId": SURFACE_ID, "path": "/", "value": {"form": form, "hidden": hidden, "records": {}}}},
        ]

    def _edit_messages(self, record, form, skipped, editors):
        """Kaydın kartını düzenleme formuyla değiştiren A2UI mesajlarını üretir; ekranın geri kalanına dokunulmaz.

        Kartın kendi bileşenleri ekranda kalır, yalnızca kartın içeriği forma çevrilir. Cancel bu yüzden sunucuya
        gelmez: iframe uygulaması kartı eski içeriğine geri bağlar (cancel_edit). Kaydetme hatası formun içinde,
        /errors/<kart kimliği> yoluna bağlı ErrorText bileşeninde görünür. 'editors', satır alanlarının hazır
        bileşenleridir (mcp.line.form._editor).
        """
        card = self.env['mcp.a2ui']._card_id(record)
        path = f"/edit/{card}"
        prefix = f"{card}_form"
        children = [f"{prefix}_title"]
        components = [{"id": f"{prefix}_title", "component": "Text", "variant": "h4",
                       "text": self.env._("Edit: %s", record.display_name)}]
        for name in form:
            component = editors.get(name) or self._field_component(record._fields[name], form[name], f"{path}/form")
            components.append({"id": f"{prefix}_{name}", **component})
            children.append(f"{prefix}_{name}")
        if skipped:
            components.append({"id": f"{prefix}.skipped", "component": "Text", "variant": "caption", "text": self.env._(
                "To be changed in Odoo, as you cannot see their choices here: %s", self._labels(record, skipped))})
            children.append(f"{prefix}.skipped")
        components += [
            {"id": f"{prefix}.error", "component": "ErrorText", "text": {"path": f"/errors/{card}"}},
            {"id": f"{prefix}.save_label", "component": "Text", "text": self.env._("Save")},
            {"id": f"{prefix}.save", "component": "Button", "child": f"{prefix}.save_label", "variant": "primary",
             "action": {"event": {"name": "save_record", "context": {
                 "model": record._name, "res_id": record.id, "form_id": str(uuid.uuid4()),
                 "form": {"path": f"{path}/form"}, "original": {"path": f"{path}/original"}}}}},
            {"id": f"{prefix}.cancel_label", "component": "Text", "text": self.env._("Cancel")},
            {"id": f"{prefix}.cancel", "component": "Button", "child": f"{prefix}.cancel_label",
             "action": {"event": {"name": "cancel_edit", "context": {"card": card}}}},
            {"id": f"{prefix}.buttons", "component": "Row", "children": [f"{prefix}.save", f"{prefix}.cancel"]},
            {"id": prefix, "component": "Column", "children": [*children, f"{prefix}.error", f"{prefix}.buttons"]},
            {"id": card, "component": "Card", "child": prefix},
        ]
        return [
            {"version": A2UI_VERSION, "updateDataModel": {
                "surfaceId": SURFACE_ID, "path": path, "value": {"form": form, "original": form}}},
            {"version": A2UI_VERSION, "updateDataModel": {"surfaceId": SURFACE_ID, "path": f"/errors/{card}", "value": ""}},
            {"version": A2UI_VERSION, "updateComponents": {"surfaceId": SURFACE_ID, "components": components}},
        ]

    def _field_component(self, field, value, path, domain=None, label=None, required=None):
        """Alanın türüne uygun giriş bileşenini döndürür; zorunlu alanların etiketine yıldız eklenir.

        Değer, veri modelindeki 'path' altında alanın adına bağlanır. 'domain', 'label' ve 'required' verilmezse
        alanın kendi tanımından alınır; Odoo pencerelerinde görünüm onları değiştirebilir (mcp.wizard).
        Seçenekleri forma gömülemeyecek kadar çok olan ilişki alanı, yazdıkça arayan RecordPicker ile sorulur.

        Sayılar için A2UI'nin "number" türü kullanılmaz: o kutu, kullanıcı ondalık ayracını yazdığı anda
        tarayıcının bildirdiği boş değeri kutuya geri yazar ve yazılanı siler.
        """
        label = label or field._description_string(self.env)
        required = field.required if required is None else required
        component = {"label": f"{label} *" if required else label, "value": {"path": f"{path}/{field.name}"}}
        if field.type == 'boolean':
            return {"component": "CheckBox", **component, "label": label}
        if field.type in ('date', 'datetime'):
            return {"component": "DateTimeInput", **component, "enableDate": True, "enableTime": field.type == 'datetime'}
        if field.type in CHOICE_TYPES:
            options = self._options(field, value, domain)
            if options is None:
                if domain is None:
                    domain = self.env['mcp.a2ui']._plain_domain(field.get_comodel_domain(self.env[field.model_name]))
                return {"component": "RecordPicker", **component, "multiple": field.type == 'many2many',
                        "selected": self._record_options(self._selected_records(field, value)),
                        **self._search_properties(f"{path}/{field.name}".strip('/').replace('/', '.'), field.comodel_name, domain)}
            return {"component": "ChoicePicker", **component, "options": options,
                    "variant": "multipleSelection" if field.type == 'many2many' else "mutuallyExclusive",
                    "filterable": len(options) > FILTER_MIN_OPTIONS}
        return {"component": "TextField", **component, "variant": "longText" if field.type in ('text', 'html') else "shortText"}

    def _saved_messages(self, record):
        """Ekranın içeriğini, oluşan kaydın butonlarıyla birlikte kartıyla değiştiren A2UI mesajlarını üretir."""
        A2ui = self.env['mcp.a2ui']
        root = {"id": "root", "component": "Column", "children": [A2ui._card_id(record)]}
        return [
            {"version": A2UI_VERSION, "updateComponents": {"surfaceId": SURFACE_ID, "components": [root]}},
            *A2ui._record_messages(record),
        ]
