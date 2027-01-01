# -*- coding: utf-8 -*-
import itertools
import json
import uuid

from lxml import etree

from odoo import models
from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tools import html2plaintext
from odoo.tools.misc import hash_sign, verify_hash_signed
from odoo.tools.view_validation import get_expression_field_names

from .mcp_card_layout import CARD_FIELD_TYPES
from .mcp_form import FORM_TYPES
from .mcp_server import _json_dumps

# Açılan pencerenin bilgilerini taşıyan imzalı metnin kapsamı ve geçerlilik süresi.
TOKEN_SCOPE = 'bigmcp-wizard'
TOKEN_HOURS = 24
# Pencerede içeriği tek bir yazı olarak gösterilen etiketler ve yazısı gösterilmeyen etiketler.
TEXT_TAGS = frozenset({'p', 'li', 'h1', 'h2', 'h3', 'h4'})
SKIPPED_TAGS = frozenset({'footer', 'header', 'button', 'label', 'widget', 'chatter'})
# Yazı olarak gösterilmek için gereken en az harf sayısı; alanların yanındaki "%" gibi işaretleri eler.
MIN_TEXT_LETTERS = 3


class McpWizard(models.AbstractModel):
    """Kart butonlarının açtığı Odoo pencerelerini (sihirbaz) kartın içinde gösterir ve çalıştırır.

    Bir buton Odoo'da çoğu zaman ek bilgi isteyen bir pencere açar: ödeme tarihi, kaybetme nedeni, fatura türü...
    Burası pencerenin form görünümünü okur, alanlarını A2UI formuna çevirir ve penceredeki butonu çalıştırır. Hangi
    alanın görüneceğini, zorunlu ya da kilitli olduğunu Odoo'nun kendi görünümü belirler; değerler web istemcisinin
    kullandığı onchange ile hesaplanır. Bu yüzden pencereye özel kod gerekmez.

    Pencere açıkken veritabanında hiçbir şey tutulmaz. Hangi pencerenin hangi kayıtla açıldığı, iframe'e verilen
    imzalı bir metinde (token) taşınır; kullanıcının doldurduğu alanlar her çağrıda yeniden gelir ve pencere baştan
    hesaplanır. Çalıştırılan pencere mcp.form'da işaretlenir, aynı pencere ikinci kez çalıştırılamaz.
    """
    _name = 'mcp.wizard'
    _description = 'MCP Wizard Card'

    # ------------------------------------------------------------------
    # Kart butonu
    # ------------------------------------------------------------------
    def _run_button(self, record, method):
        """Kart butonunu çalıştırır; (asistana gidecek metin, A2UI mesajları) ikilisini döndürür.

        Buton bir Python yöntemidir ya da, adında nokta varsa, bir pencere eyleminin dış kimliğidir (ör.
        crm.crm_lead_lost_action). Sonuç bir pencere açıyorsa pencere kartta gösterilir (_follow).
        """
        context = {}
        if '.' in method:
            action = self.env['ir.actions.actions']._for_xml_id(method)
            context = self._button_context(record, action['id'])
        else:
            action = self.env['mcp.server']._tool_call_method(record._name, method, ids=record.ids)
        return self._follow(record, method, action, record, context)

    def _available_actions(self, record):
        """Kaydın Odoo formunun başlığında kullanıcının o anda gördüğü butonları asistan için liste olarak döndürür (record_actions aracı).

        Karttaki butonlardan farklıdır: onları yönetici seçer, burada ise formun bütün butonları vardır. Görünüm
        kullanıcıyla okunduğu için başka gruplara ait butonlar gelmez; gizlenme koşulları kaydın değerleriyle hesaplanır.
        Yöntem çağıran butonda 'method', bilgi isteyen pencere açan butonda 'window' (pencerenin modeli) bulunur.
        Listeye ya da rapora götüren butonlar alınmaz. 'context' de verilir, çünkü aynı yöntemi çağıran iki buton
        yalnızca onunla ayrılabilir (ör. teklif gönderme ile proforma gönderme).
        """
        A2ui = self.env['mcp.a2ui']
        form = etree.fromstring(record.get_view(view_type='form')['arch'])
        actions = []
        for node in form.xpath("//header//button[@type='object' or @type='action'][@string]"):
            if any(A2ui._node_holds(parent, 'invisible', record) for parent in (node, *node.iterancestors())):
                continue
            action = {'label': node.get('string')}
            context = self._node_context(node, record)
            if node.get('type') == 'object':
                action['method'] = node.get('name')
            else:
                xmlid = self.env['mcp.card.layout']._wizard_action_xmlid(node.get('name'))
                if not xmlid:
                    continue
                window = self.env['ir.actions.actions']._for_xml_id(xmlid)
                action['window'] = window['res_model']
                context = self._window_context(window, record, context)
            if context:
                action['context'] = context
            if node.get('confirm'):
                action['confirm'] = node.get('confirm')
            # Formlarda aynı buton, yalnızca rengi farklı iki kopya olarak bulunabilir.
            if action not in actions:
                actions.append(action)
        return actions

    def _button_context(self, record, action_id):
        """Formun başlığında bu pencereyi açan ve o anda görünen butonun context'ini döndürür (ör. faturanın türü)."""
        A2ui = self.env['mcp.a2ui']
        form = A2ui._layout(record._name)['form']
        for node in form.xpath("//header//button[@type='action'][@name=$name]", name=str(action_id)):
            if not A2ui._node_holds(node, 'invisible', record):
                return self._node_context(node, record)
        return {}

    def _node_context(self, node, record):
        """Görünümdeki bir butonun context'ini kaydın değerleriyle hesaplar."""
        A2ui = self.env['mcp.a2ui']
        expression = node.get('context') or '{}'
        return A2ui._evaluate(expression, {
            'active_model': record._name, 'active_id': record.id, 'active_ids': record.ids,
            **A2ui._expression_values(expression, record)})

    def _follow(self, record, method, action, source, context):
        """Çalıştırılan butonun döndürdüğü eylemi kartta karşılar; (asistana gidecek metin, A2UI mesajları) ikilisini döndürür.

        Eylem yoksa kart güncellenir. Bilgi isteyen pencere formuyla açılır. Kartta gösterilemeyen her şey (başka bir
        kaydın ekranı, liste, belge, kartın çizemediği pencere) kartın altına Odoo bağlantısıyla yazılır; böylece
        kullanıcı işin yarım kaldığını sanmaz ya da bittiğini düşünmez.

        'source', butonun üzerinde çalıştığı kayıttır: kartın kaydı ya da bir önceki pencere. 'context', pencerenin
        hesaplanacağı ek değerlerdir.
        """
        A2ui = self.env['mcp.a2ui']
        done = f"{method} done on {record._name} {record.id}."
        kind = action.get('type') if isinstance(action, dict) else None
        if kind in (None, 'ir.actions.act_window_close'):
            return done, A2ui._record_messages(record)
        if kind == 'ir.actions.client' and action.get('tag') == 'display_notification':
            message = str((action.get('params') or {}).get('message') or '')
            return f"{done} Odoo says: {message}", A2ui._record_messages(record, message)
        if kind == 'ir.actions.act_url':
            url = action['url']
            return f"{done} It opens {url}.", A2ui._record_messages(
                record, self.env._("This continues on another page."), url if '://' in url else f"{self.get_base_url()}{url}")
        name = action.get('name') or action.get('display_name') or method
        if kind == 'ir.actions.act_window' and action.get('res_model') in self.env:
            Target = self.env[action['res_model']]
            if Target._transient:
                opened = self._open(record, method, action, source, context)
                if opened:
                    return opened
            elif action.get('res_id'):
                target = Target.browse(action['res_id'])
                return (f"{done} It opened {target._name} {target.id} ({target.display_name}).",
                        A2ui._record_messages(record, self.env._("Opened: %s", target.display_name), A2ui._record_url(target)))
        return (f"{method} on {record._name} {record.id} opened the Odoo screen '{name}', which cannot be shown in the chat. "
                "The user has to continue in Odoo; do not say the work is finished.",
                A2ui._record_messages(record, self.env._("“%s” cannot be shown here.", name), A2ui._record_url(record)))

    # ------------------------------------------------------------------
    # Araçların çağırdığı işlemler
    # ------------------------------------------------------------------
    def _open(self, record, method, action, source, context):
        """Eylemin açtığı pencereyi kartta gösterir; kartta çizilemeyen pencerede None döndürür."""
        views = action.get('views') or [(action.get('view_id'), (action.get('view_mode') or 'form').split(',')[0])]
        view_id, view_type = views[0]
        if view_type != 'form':
            return None
        state = {
            'guid': str(uuid.uuid4()), 'uid': self.env.uid, 'model': record._name, 'res_id': record.id, 'method': method,
            'wizard': action['res_model'], 'wizard_id': action.get('res_id') or False,
            # read() bir many2one'ı (kimlik, ad) ikilisi olarak verir.
            'view_id': view_id[0] if isinstance(view_id, (list, tuple)) else view_id or False,
            'title': action.get('name') or '',
            'context': self._window_context(action, source, context),
        }
        messages = self._messages(record, json.loads(_json_dumps(state)), {})
        text = (f"{method} on {record._name} {record.id} opened the window '{state['title']}' in the card. "
                "Nothing is done until the user completes it there.")
        return messages and (text, messages)

    def _window_context(self, action, source, context):
        """Bir eylemin açtığı pencerenin context'ini web istemcisindeki sırayla kurar.

        Sıra şöyledir: butonun context'i ('context'), üzerinde çalışılan kayıt (active_id...) ve eylemin kendi context'i.
        Başka pencereden gelen "default_" değerlerini çağıran önceden ayıklar.
        """
        context = {**context, 'active_model': source._name, 'active_id': source.id, 'active_ids': source.ids}
        own = action.get('context') or {}
        if isinstance(own, str):
            own = self.env['mcp.a2ui']._evaluate(own, {**context, 'context': {**self.env.context, **context}})
        return {**context, **own}

    def _change(self, token, form, original, touched):
        """Kullanıcı bir alanı değiştirince pencereyi yeniden hesaplayıp çizen A2UI mesajlarını döndürür; hiçbir şey kaydetmez.

        Değişiklik, kartta çizilemeyen bir alanı görünür yapabilir; o durumda kullanıcı Odoo'ya yönlendirilir.
        """
        record, state = self._read_token(token)
        messages = self._messages(record, state, self._touched(form, original, touched))
        if messages is None:
            raise UserError(self.env._("With this choice the window needs details that cannot be entered here. Please continue in Odoo."))
        return messages

    def _run(self, token, button, form, original, touched):
        """Penceredeki butonu çalıştırır; (asistana gidecek metin, A2UI mesajları) ikilisini döndürür.

        Pencerenin kaydı, web istemcisinde olduğu gibi, görünümdeki değerlerle oluşturulur ve butonun yöntemi onun
        üzerinde çağrılır. 'button' butonun görünümdeki sırasıdır: aynı yöntemi farklı context ile çağıran iki buton
        olabilir. Dönen eylem yeni bir pencere açabilir (_follow).
        """
        record, state = self._read_token(token)
        Form = self.env['mcp.form']
        if Form._saved_record(state['guid']):
            raise UserError(self.env._("This window was already used. Press the button on the card again to open a new one."))
        touched = self._touched(form, original, touched)
        arch, wizard, values, draft = self._draft(state, touched)
        buttons = self._buttons(arch, draft)
        if button not in buttons:
            raise UserError(self.env._("This button is no longer available. Cancel and open the window again."))
        node = buttons[button]
        # Kullanıcının boşalttığı sayı kutusu kayıtta 0 olur; zorunluluk bu yüzden önce ekrandaki değere göre denetlenir.
        missing = [part['label'] for part in self._parts(arch, draft)
                   if part['kind'] == 'input' and part['required'] and form.get(part['field'].name, Form._to_input(draft, part['field'].name)) in ('', [])]
        if missing:
            raise UserError(self.env._("Please fill in: %s", ", ".join(missing)))
        context = self._node_context(node, draft)
        values = self._values_to_save(arch, wizard, values, draft, touched)
        if not wizard:
            wizard = wizard.create(values)
        elif values:
            wizard.write(values)
        Form._mark_saved(state['guid'], record)
        if node.get('type') == 'action':
            action = self.env['ir.actions.actions'].browse(int(node.get('name')))
            action = self.env[action.sudo().type].browse(action.id)._get_action_dict()
        else:
            action = self.env['mcp.server']._tool_call_method(
                wizard._name, node.get('name'), ids=wizard.ids, context={**state['context'], **context})
        inherited = {key: value for key, value in {**state['context'], **context}.items() if not key.startswith('default_')}
        return self._follow(record, f"{state['method']} ({node.get('name')})", action, wizard, inherited)

    def _read_token(self, token):
        """İmzalı metni doğrular; (kartın kaydı, pencere bilgisi) ikilisini döndürür. Süresi dolmuş ya da başka kullanıcıya ait metni reddeder."""
        state = verify_hash_signed(self.sudo().env, TOKEN_SCOPE, token)
        if not state or state['uid'] != self.env.uid:
            raise UserError(self.env._("This window has expired. Press the button on the card again to open a new one."))
        return self.env['mcp.server']._model(state['model']).browse(state['res_id']), state

    def _touched(self, form, original, touched):
        """Kullanıcının pencere açıldığından beri değiştirdiği bütün alanları, ekran değerleriyle döndürür."""
        Form = self.env['mcp.form']
        return {**touched, **{name: value for name, value in form.items() if Form._differs(value, original.get(name))}}

    # ------------------------------------------------------------------
    # Pencerenin değerleri
    # ------------------------------------------------------------------
    def _draft(self, state, touched):
        """Pencereyi, kullanıcının değiştirdiği alanlarla birlikte baştan hesaplar.

        (görünüm ağacı, pencere modeli, değerler, kaydedilmemiş kayıt) dörtlüsünü döndürür. Pencere modeli, eylem var
        olan bir pencere kaydını açtıysa o kayıt, yoksa boş kayıt kümesidir. Varsayılanlar ve hesaplanan alanlar web
        istemcisinin kullandığı onchange yönteminden gelir. Kaydedilmemiş kayıt, koşulları hesaplamak ve değerleri
        göstermek içindir.
        """
        Wizard = self.env['mcp.server']._model(state['wizard']).with_context(**state['context'])
        wizard = Wizard.browse(state['wizard_id'] or [])
        arch = etree.fromstring(wizard.get_view(state['view_id'] or None, 'form')['arch'])
        spec = self._fields_spec(arch, Wizard)
        unknown = [name for name in touched if name not in spec]
        if unknown:
            raise UserError(self.env._("Model %(model)s has no such fields: %(names)s", model=Wizard._name, names=", ".join(unknown)))
        Form = self.env['mcp.form']
        changes = {name: Form._from_input(Wizard._fields[name], value) for name, value in touched.items()}
        changes = {name: False if value is None else value for name, value in changes.items()}
        virtual_ids = itertools.count(1)
        values = {}
        if not wizard:
            values = self._merge({}, Wizard.onchange({}, [], spec).get('value', {}), virtual_ids)
        if changes:
            values.update(changes)
            # onchange verilen sözlüğü değiştirir, bu yüzden kopyası gönderilir.
            values = self._merge(values, wizard.onchange(dict(values), list(changes), spec).get('value', {}), virtual_ids)
        draft = wizard.new(values, origin=wizard) if values or not wizard else wizard
        return arch, wizard, values, draft

    def _fields_spec(self, arch, Wizard):
        """onchange'e verilecek alan listesini görünümden çıkarır; satır alanlarının alt görünümündeki alanlar da eklenir."""
        spec = {}
        for node in arch.xpath("//field[not(ancestor::field)]"):
            name = node.get('name')
            field = Wizard._fields[name]
            spec.setdefault(name, {})
            if field.type in ('one2many', 'many2many'):
                lines = spec[name].setdefault('fields', {})
                for child in node.xpath("./list//field | ./form//field | ./kanban//field"):
                    if child.xpath("count(ancestor::field)") == 1:
                        lines.setdefault(child.get('name'), {})
        return spec

    def _merge(self, values, changes, virtual_ids):
        """onchange sonucunu ('changes') eldeki değerlerin üzerine işler.

        onchange, satır alanlarını önceki hallerine göre komut olarak verir; komutlar birleştirilmezse yeni satırlar
        yinelenir ya da değişiklikleri kaybolur. Kimliği olmayan yeni satırlara geçici bir kimlik verilir ki sonraki
        komutlar onları bulabilsin.
        """
        result = dict(values)
        for name, value in changes.items():
            if not (isinstance(value, list) and value and isinstance(value[0], (list, tuple))):
                result[name] = value
                continue
            lines = {}
            for code, key, *rest in [*(result.get(name) or []), *value]:
                line = rest[0] if rest else None
                if code == Command.CLEAR:
                    lines = {}
                elif code == Command.SET:
                    lines = {res_id: (Command.LINK, res_id, 0) for res_id in line}
                elif code == Command.CREATE:
                    key = key or f"virtual_{next(virtual_ids)}"
                    lines[key] = (Command.CREATE, key, line)
                elif code == Command.UPDATE and lines.get(key, (None,))[0] == Command.CREATE:
                    lines[key] = (Command.CREATE, key, {**lines[key][2], **line})
                elif code == Command.UPDATE:
                    # Bağlama komutundan ayrı tutulur: yeni kayıtta satırın önce bağlanması, sonra değişmesi gerekir.
                    previous = lines.get(('update', key), (None, None, {}))[2]
                    lines['update', key] = (Command.UPDATE, key, {**previous, **line})
                elif code == Command.LINK:
                    lines[key] = (Command.LINK, key, 0)
                else:
                    # Silme ve çözme: satırı bu pencere eklediyse iz bırakmadan kalkar, yoksa komut kayda gider.
                    lines.pop(('update', key), None)
                    if lines.pop(key, None) is None:
                        lines[key] = (code, key, 0)
            result[name] = list(lines.values())
        return result

    def _values_to_save(self, arch, wizard, values, draft, touched):
        """Pencerenin kaydına yazılacak değerleri döndürür: web istemcisi gibi, görünümdeki salt okunur olmayan alanlar.

        Salt okunur alanlar yalnızca görünüm istiyorsa (force_save) yazılır. Var olan bir pencere kaydında yalnızca
        değişen değerler bulunur, çünkü 'values' orada değişikliklerden ibarettir.
        """
        names = {node.get('name') for node in arch.xpath("//field[not(ancestor::field)]")
                 if node.get('force_save') in ('1', 'True') or not self._is_locked(node, draft)}
        result = {name: value for name, value in values.items() if name in names or name in touched}
        for name, value in result.items():
            if wizard._fields[name].type == 'one2many' and value:
                line_fields = self.env[wizard._fields[name].comodel_name]._fields
                result[name] = [
                    (command[0], command[1], {key: item for key, item in command[2].items() if not line_fields[key].readonly})
                    if command[0] in (Command.CREATE, Command.UPDATE) else command for command in value]
        return result

    # ------------------------------------------------------------------
    # Görünümün okunması
    # ------------------------------------------------------------------
    def _is_locked(self, node, draft):
        """Alanın pencerede o anda salt okunur olup olmadığını döndürür; görünüm belirtmiyorsa alanın tanımı geçerlidir."""
        if node.get('readonly'):
            return self.env['mcp.a2ui']._node_holds(node, 'readonly', draft)
        return draft._fields[node.get('name')].readonly

    def _buttons(self, arch, draft):
        """Pencerenin altında o anda görünen butonları {görünümdeki sıra: düğüm} olarak döndürür; "Cancel" gibi kapatma butonları alınmaz."""
        A2ui = self.env['mcp.a2ui']
        return {index: node for index, node in enumerate(arch.xpath("//footer//button"))
                if node.get('type') in ('object', 'action') and not any(
                    A2ui._node_holds(parent, 'invisible', draft) for parent in (node, *node.iterancestors()))}

    def _parts(self, arch, draft):
        """Pencerede o anda görünenleri sırasıyla listeler.

        Her parça bir sözlüktür: {'kind': 'text', 'text'}, {'kind': 'value', 'label', 'field'} (salt okunur alan),
        {'kind': 'input', 'label', 'field', 'node', 'required'} (doldurulan alan) ya da {'kind': 'unsupported', 'label'}
        (kartta çizilemeyen, doldurulması beklenen alan). Görünümde iki kez geçen alan bir kez alınır.
        """
        A2ui = self.env['mcp.a2ui']
        labels = {}
        for node in arch.iter('label'):
            if not A2ui._node_holds(node, 'invisible', draft):
                labels.setdefault(node.get('for'), node.get('string') or (node.text or '').strip())
        parts = []
        seen = set()
        for node in self._visible_nodes(arch, draft):
            if node.tag != 'field':
                text = " ".join(self._text(node, draft).split())
                if sum(char.isalpha() for char in text) >= MIN_TEXT_LETTERS:
                    parts.append({'kind': 'text', 'text': text})
                continue
            name = node.get('name')
            field = draft._fields[name]
            if name in seen:
                continue
            seen.add(name)
            label = node.get('string') or labels.get(name) or field._description_string(self.env)
            if not self._is_locked(node, draft):
                required = A2ui._node_holds(node, 'required', draft) if node.get('required') else field.required
                if field.type in FORM_TYPES and self.env['mcp.form']._can_list(field):
                    parts.append({'kind': 'input', 'label': label, 'field': field, 'node': node, 'required': required})
                else:
                    parts.append({'kind': 'unsupported', 'label': label})
            elif field.type == 'html':
                text = html2plaintext(draft[name] or '').strip()
                if text:
                    parts.append({'kind': 'text', 'text': text})
            elif field.type in CARD_FIELD_TYPES and field.type not in ('binary', 'one2many'):
                parts.append({'kind': 'value', 'label': label, 'field': field})
        return parts

    def _visible_nodes(self, node, draft):
        """Görünüm ağacını sırayla gezer ve görünen alanlar ile yazı düğümlerini verir.

        Paragraflar ve uyarı kutuları, içlerinde doldurulacak bir alan yoksa tek bir yazı sayılır. Alan içermeyen diğer
        kutuların yazısı da alınır.
        """
        if (not isinstance(node.tag, str) or node.tag in SKIPPED_TAGS
                or self.env['mcp.a2ui']._node_holds(node, 'invisible', draft)):
            return
        if node.tag == 'field':
            yield node
            return
        fields = node.xpath(".//field")
        is_text = node.tag in TEXT_TAGS or 'alert' in (node.get('class') or '').split()
        if is_text and all(self._is_locked(field, draft) for field in fields) or node.tag in ('div', 'span') and not fields:
            yield node
            return
        for child in node:
            yield from self._visible_nodes(child, draft)

    def _text(self, node, draft):
        """Bir yazı düğümünün görünen metnini, içindeki alanların değerleriyle birlikte döndürür."""
        parts = [node.text or '']
        for child in node:
            if isinstance(child.tag, str) and child.tag != 'button' and not self.env['mcp.a2ui']._node_holds(child, 'invisible', draft):
                if child.tag != 'field':
                    parts.append(self._text(child, draft))
                elif draft._fields[child.get('name')].type in CARD_FIELD_TYPES:
                    parts.append(self.env['mcp.a2ui']._display_value(draft, child.get('name')))
            parts.append(child.tail or '')
        return " ".join(parts)

    def _is_live(self, arch, names):
        """Alanlardan birinin değişmesi pencerenin geri kalanını etkiliyor mu? Etkilemiyorsa her değişiklikte sunucuya sorulmaz."""
        used = set()
        for node in arch.iter(etree.Element):
            if node.tag == 'field' and node.get('on_change') == '1' and node.get('name') in names:
                return True
            for attribute in ('invisible', 'readonly', 'required', 'domain'):
                used |= get_expression_field_names(node.get(attribute))
        return not used.isdisjoint(names)

    # ------------------------------------------------------------------
    # A2UI mesajları
    # ------------------------------------------------------------------
    def _messages(self, record, state, touched):
        """Kartın içeriğini pencerenin formuyla değiştiren A2UI mesajlarını üretir; pencere kartta çizilemiyorsa None döndürür.

        Çizilemeyen pencere: butonu olmayan ya da kullanıcının doldurması beklenen satır, dosya gibi alanları olan
        pencere. Onu eksik göstermek yanlış sonuç verebileceği için kullanıcı Odoo'ya yönlendirilir.

        Kartın kendi bileşenleri ekranda kalır, Cancel bu yüzden sunucuya gelmez (bkz. mcp.form._edit_messages). Form
        LiveForm bileşeninin içindedir: kullanıcı bir alanı değiştirip çıkınca wizard_change olayını gönderir.
        """
        A2ui = self.env['mcp.a2ui']
        Form = self.env['mcp.form']
        arch, _wizard, _values, draft = self._draft(state, touched)
        parts = self._parts(arch, draft)
        buttons = self._buttons(arch, draft)
        if not buttons or any(part['kind'] == 'unsupported' for part in parts):
            return None
        card = A2ui._card_id(record)
        path = f"/wizard/{card}"
        prefix = f"{card}_wizard"
        token = hash_sign(self.sudo().env, TOKEN_SCOPE, state, expiration_hours=TOKEN_HOURS)
        context = {"model": record._name, "res_id": record.id, "token": token, "form": {"path": f"{path}/form"},
                   "original": {"path": f"{path}/original"}, "touched": {"path": f"{path}/touched"}}
        children = [f"{prefix}_title"]
        components = [{"id": f"{prefix}_title", "component": "Text", "variant": "h4",
                       "text": state['title'] or arch.get('string') or record.display_name}]
        form = {}
        items = None
        for index, part in enumerate(parts):
            if part['kind'] == 'value':
                value = A2ui._display_value(draft, part['field'].name)
                if items is None:
                    items = []
                    components.append({"id": f"{prefix}.{index}", "component": "FieldList", "items": items})
                    children.append(f"{prefix}.{index}")
                items.append({"label": part['label'], "value": value})
                continue
            items = None
            if part['kind'] == 'text':
                component_id = f"{prefix}.{index}"
                component = {"component": "Text", "text": part['text'], "variant": "caption"}
            else:
                field = part['field']
                form[field.name] = Form._to_input(draft, field.name)
                component_id = f"{prefix}_{field.name}"
                domain = A2ui._field_domain(field, part['node'], draft) if field.relational else None
                component = Form._field_component(field, form[field.name], f"{path}/form", domain, part['label'], part['required'])
            components.append({"id": component_id, **component})
            children.append(component_id)
        button_ids = []
        for index, node in buttons.items():
            button_id = f"{prefix}.button{index}"
            components += [
                {"id": button_id, "component": "Button", "child": f"{button_id}_label",
                 **({"variant": "primary"} if 'btn-secondary' not in (node.get('class') or '') else {}),
                 "action": {"event": {"name": "run_wizard", "context": {**context, "button": index, "method": node.get('name')}}}},
                {"id": f"{button_id}_label", "component": "Text",
                 "text": node.get('string') or " ".join("".join(node.itertext()).split()) or node.get('name')},
            ]
            button_ids.append(button_id)
        components += [
            {"id": f"{prefix}.cancel_label", "component": "Text", "text": self.env._("Cancel")},
            {"id": f"{prefix}.cancel", "component": "Button", "child": f"{prefix}.cancel_label",
             "action": {"event": {"name": "cancel_edit", "context": {"card": card}}}},
            {"id": f"{prefix}.error", "component": "ErrorText", "text": {"path": f"/errors/{card}"}},
            {"id": f"{prefix}.buttons", "component": "Row", "children": [*button_ids, f"{prefix}.cancel"]},
            {"id": f"{prefix}.column", "component": "Column", "children": [*children, f"{prefix}.error", f"{prefix}.buttons"]},
            {"id": prefix, "component": "LiveForm", "child": f"{prefix}.column", "live": self._is_live(arch, set(form)),
             "action": {"event": {"name": "wizard_change", "context": context}}},
            {"id": card, "component": "Card", "child": prefix},
        ]
        return [
            A2ui._data_message(path, {"form": form, "original": form, "touched": touched}),
            A2ui._data_message(f"/errors/{card}", ""),
            A2ui._components_message(components),
        ]
