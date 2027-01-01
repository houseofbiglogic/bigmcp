# -*- coding: utf-8 -*-
import copy
import json

from odoo.fields import Command
from odoo.tests import TransactionCase

from odoo.addons.bigmcp.models.mcp_server import A2UI_META_KEY

PARTNER_FORM = """
<form>
    <header>
        <button name="action_archive" type="object" string="Archive" invisible="not active" confirm="Archive it?"/>
        <button name="action_unarchive" type="object" string="Restore" invisible="active"/>
        <button name="action_archive" type="object" string="Admin only" groups="base.group_system"/>
        <button name="%(window)d" type="action" string="Add menu" context="{'default_name': name}"/>
    </header>
    <sheet>
        <field name="active" invisible="1"/>
        <field name="name"/>
        <field name="phone"/>
        <field name="country_id"/>
        <field name="child_ids"><list><field name="name"/><field name="phone"/></list></field>
    </sheet>
</form>
"""


class McpCase(TransactionCase):
    """MCP araçlarını gerçek bir kullanıcının yetkileriyle deneyen testlerin ortak hazırlığı.

    Kullanıcı yönetici değildir: MCP User rolüne ve kişi düzenleme yetkisine sahiptir. Kişi kartının ve formunun içeriği
    kurulu modüllere göre değişmesin diye res.partner için sabit bir form görünümü ve kart düzeni oluşturulur.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = cls._create_user('mcp_user', 'bigmcp.group_user', 'base.group_partner_manager')
        cls.reader = cls._create_user('mcp_reader_role', 'bigmcp.group_readonly', 'base.group_partner_manager')
        cls.server = cls.env['mcp.server'].with_user(cls.user)
        cls.env['ir.ui.view'].create({
            'name': 'mcp.test.partner.form', 'model': 'res.partner', 'type': 'form', 'mode': 'primary', 'priority': -1,
            'arch': PARTNER_FORM % {'window': cls.env.ref('base.act_menu_create').id},
        })
        cls._create_layout('res.partner', ['phone', 'country_id', 'child_ids'], [
            {'method': 'action_archive', 'label': 'Archive', 'domain': "[('active', '=', True)]"}])

    @classmethod
    def _create_user(cls, login, *groups):
        """Verilen gruplara sahip bir iç kullanıcı oluşturur."""
        return cls.env['res.users'].with_context(no_reset_password=True).create({
            'name': login, 'login': login, 'email': f'{login}@example.com',
            'group_ids': [Command.set([cls.env.ref(group).id for group in ('base.group_user', *groups)])],
        })

    @classmethod
    def _create_layout(cls, model, field_names, buttons):
        """Modelin kart düzenini, veritabanında olanın yerine koyarak oluşturur."""
        Layout = cls.env['mcp.card.layout']
        Layout.search([('model_name', '=', model)]).unlink()
        return Layout.create({
            'model_id': cls.env['ir.model']._get_id(model),
            'field_line_ids': [
                Command.create({'sequence': index, 'field_id': cls.env['ir.model.fields']._get(model, name).id})
                for index, name in enumerate(field_names)],
            'button_ids': [Command.create(button) for button in buttons],
        })

    def _server(self, server):
        """Verilen sunucuyu, verilmemişse testin kullanıcısınınkini döndürür.

        mcp.server her zaman boş bir kayıt kümesidir ve boş küme "yanlış" sayılır; bu yüzden "server or self.server"
        yazılamaz, yoksa test başka bir kullanıcı adına çalışır ve yetki denetimi hiç denenmemiş olur.
        """
        return self.server if server is None else server

    def _call(self, name, server=None, **arguments):
        """Aracı bir MCP istemcisi gibi çağırır ve başarılı sonucun JSON içeriğini döndürür."""
        result = self._server(server)._call_mcp_tool(name, arguments)
        self.assertFalse(result.get('isError'), result['content'][0]['text'])
        return json.loads(result['content'][0]['text'])

    def _error(self, name, server=None, **arguments):
        """Aracın hata vermesini bekler ve asistana giden hata metnini döndürür."""
        result = self._server(server)._call_mcp_tool(name, arguments)
        self.assertTrue(result.get('isError'), result['content'][0]['text'])
        return result['content'][0]['text']


class McpScreen:
    """Claude'un içindeki ekranın tarayıcısız karşılığı: A2UI mesajlarını işler ve butonların çağırdığı araçları çağırır.

    'data' ekranın veri modelidir; testler kullanıcının yazdıklarını doğrudan oraya yazar. Yalnızca ekranda görünen,
    yani kökten ulaşılabilen bileşenlerin butonlarına basılabilir; böylece kaybolması gereken bir butonun gerçekten
    kaybolduğu da denenmiş olur.
    """

    def __init__(self, case, server=None):
        self.case = case
        self.server = case.server if server is None else server
        self.components = {}
        self.data = {}

    def call(self, name, **arguments):
        """Aracı çağırır, dönen mesajları ekrana işler ve asistana giden metni döndürür."""
        result = self.server._call_mcp_tool(name, arguments)
        self.case.assertFalse(result.get('isError'), result['content'][0]['text'])
        # JSON'a çevirmek, sonucun istemciye gerçekten gönderilebildiğini de gösterir.
        for message in json.loads(json.dumps(result['_meta'][A2UI_META_KEY])):
            self._draw(message)
        return result['content'][0]['text']

    def find(self, event, **wanted):
        """Ekranda görünen ve context'i 'wanted' değerlerini taşıyan ilk olayı döndürür; yoksa None."""
        for component in self.visible():
            for found in self._events(component):
                if found['name'] == event and wanted.items() <= found['context'].items():
                    return found
        return None

    def press(self, event, **wanted):
        """Olayı ekranda bulup çalıştırır, yani kullanıcının tıklamasını taklit eder."""
        found = self.find(event, **wanted)
        self.case.assertTrue(found, f"{event} is not on the screen")
        return self.fire(found)

    def fire(self, event):
        """Bir olayın aracını, context'indeki veri yollarını ekrandaki değerlerle doldurarak çağırır."""
        return self.call(event['name'], **self.arguments(event))

    def arguments(self, event):
        """Olayın context'ini araç argümanlarına çevirir: {'path': ...} değerlerinin yerine ekrandaki veri konur."""
        return {key: copy.deepcopy(self._read(value['path'])) if isinstance(value, dict) and set(value) == {'path'} else value
                for key, value in event['context'].items()}

    def visible(self):
        """Kökten başlayarak ekranda görünen bileşenleri verir; var olmayan bir bileşene bağlantı hata verir."""
        pending = ['root']
        while pending:
            component = self.components[pending.pop(0)]
            yield component
            rows = component.get('rows')
            pending += [
                *component.get('children', []), *([component['child']] if 'child' in component else []),
                *(row['card'] for row in (rows if isinstance(rows, list) else []) if 'card' in row)]

    def _draw(self, message):
        """Tek bir A2UI mesajını uygular."""
        if 'createSurface' in message:
            self.components, self.data = {}, {}
        elif 'updateComponents' in message:
            self.components.update({item['id']: item for item in message['updateComponents']['components']})
        else:
            update = message['updateDataModel']
            keys = update['path'].strip('/').split('/')
            if keys == ['']:
                self.data = update['value']
                return
            target = self.data
            for key in keys[:-1]:
                target = target.setdefault(key, {})
            target[keys[-1]] = update['value']

    def _read(self, path):
        """Veri modelindeki bir yolun değerini döndürür."""
        value = self.data
        for key in path.strip('/').split('/'):
            value = value[key]
        return value

    def _events(self, value):
        """Bir bileşenin içindeki bütün olayları ({'name', 'context'}) verir."""
        if isinstance(value, dict):
            if isinstance(value.get('event'), dict):
                yield value['event']
            for item in value.values():
                yield from self._events(item)
        elif isinstance(value, list):
            for item in value:
                yield from self._events(item)
