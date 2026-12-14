# -*- coding: utf-8 -*-
import base64
import json

from odoo.exceptions import ValidationError
from odoo.fields import Command
from odoo.tests import Form, HttpCase, TransactionCase, tagged

from odoo.addons.bigmcp.controllers.mcp import (
    CAPABILITIES, META_CLIENT_CAPABILITIES, META_PROTOCOL_VERSION, META_SERVER_INFO, UI_EXTENSION,
)
from odoo.addons.bigmcp.models.mcp_card_layout import MAX_DEFAULT_FIELDS
from odoo.addons.bigmcp.models.mcp_server import (
    A2UI_META_KEY, INSTRUCTIONS, MAX_SHOWN_RECORDS, STRICT_TOOLS, UI_MIME_TYPE, UI_RESOURCE_URI,
    McpInvalidParams,
)


class TestMcpTools(TransactionCase):
    """Tool behaviour through the mcp.server model, independent of the transport."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server = cls.env['mcp.server']
        partner_model = cls.env['ir.model']._get('res.partner')
        cls.env['mcp.note'].create([
            {'name': 'Partners', 'model_id': partner_model.id, 'content': 'Customers and vendors.'},
            {'name': 'Deleting', 'model_id': partner_model.id, 'method': 'unlink', 'content': 'Archive instead.'},
        ])

    def _call(self, name, **arguments):
        """Run a tool and return the decoded JSON of a successful result."""
        result = self.server._call_tool(name, arguments)
        self.assertFalse(result.get('isError'), result['content'][0]['text'])
        return json.loads(result['content'][0]['text'])

    def test_instructions_contain_global_notes(self):
        """The seeded global note is part of the initialize instructions."""
        self.assertIn('unlink = delete', self.server._instructions())

    def test_instructions_aggregation_call(self):
        """The aggregation call recommended by the instructions works as written, through call_method."""
        self.assertIn('formatted_read_group', self.server._instructions())
        groups = self._call('call_method', model='res.partner', method='formatted_read_group',
                            kwargs={'domain': [], 'groupby': ['is_company'], 'aggregates': ['__count']})
        self.assertEqual(sum(group['__count'] for group in groups), self.env['res.partner'].search_count([]))

    def test_list_models(self):
        """list_models finds a model by technical name, under the module that defines it."""
        models = self._call('list_models', query='res.partner')
        self.assertIn('res.partner', models['base'])

    def test_list_models_is_complete(self):
        """Without a query every readable model is listed; 'module' keeps the models that module defines."""
        models = self._call('list_models')
        readable = [
            name for name in self.env['ir.model'].search([]).mapped('model')
            if name in self.env and self.env[name].has_access('read')
        ]
        self.assertEqual(sum(len(group) for group in models.values()), len(readable))
        self.assertEqual(models['bigmcp'], {'mcp.a2ui': 'MCP A2UI Builder', 'mcp.note': 'MCP Note', 'mcp.server': 'MCP Server'})
        self.assertEqual(self._call('list_models', module='bigmcp'), {'bigmcp': models['bigmcp']})

    def test_describe_model(self):
        """describe_model returns fields, model-specific methods and both note scopes."""
        info = self._call('describe_model', model='res.partner')
        self.assertEqual(info['fields']['name']['type'], 'char')
        self.assertIn('address_get', info['methods'])
        self.assertNotIn('search_read', info['methods'])
        self.assertIn('Customers and vendors', info['notes'])
        self.assertIn('Archive instead', info['method_notes']['unlink'])

    def test_describe_model_generic_methods_on_request(self):
        """Methods every model has, from BaseModel or added through 'base', are only listed on request."""
        methods = self._call('describe_model', model='res.partner', include_fields=False)['methods']
        self.assertNotIn('web_read', methods)
        methods = self._call('describe_model', model='res.partner', include_fields=False,
                             include_orm_methods=True)['methods']
        self.assertIn('web_read', methods)
        self.assertIn('search_read', methods)

    def test_describe_model_flags_unsearchable_fields(self):
        """Only the fields a domain cannot use carry the 'searchable' flag, set to False."""
        fields = self._call('describe_model', model='res.partner', include_methods=False)['fields']
        self.assertIs(fields['contact_address']['searchable'], False)
        self.assertNotIn('searchable', fields['name'])

    def test_describe_model_help_only_for_named_fields(self):
        """The overview keeps every selection option but no help text; naming a field adds the help."""
        overview = self._call('describe_model', model='res.partner', include_methods=False)['fields']
        self.assertNotIn('help', overview['tz'])
        detail = self._call('describe_model', model='res.partner', fields=['tz'], include_methods=False)['fields']
        self.assertEqual(list(detail), ['tz'])
        self.assertIn('help', detail['tz'])
        self.assertEqual(detail['tz']['selection'], overview['tz']['selection'])

    def test_binary_fields_come_back_as_size(self):
        """Reads return the size of a binary field; the content needs an explicit bin_size=False."""
        attachment = self.env['ir.attachment'].create({'name': 'mcp.txt', 'raw': b'hello'})
        rows = self._call('search_read', model='ir.attachment',
                          domain=[['id', '=', attachment.id]], fields=['datas'])['records']
        self.assertNotEqual(rows[0]['datas'], 'aGVsbG8=')
        rows = self._call('call_method', model='ir.attachment', method='read',
                          ids=[attachment.id], args=[['datas']])
        self.assertNotEqual(rows[0]['datas'], 'aGVsbG8=')
        rows = self._call('call_method', model='ir.attachment', method='read',
                          ids=[attachment.id], args=[['datas']], context={'bin_size': False})
        self.assertEqual(rows[0]['datas'], 'aGVsbG8=')

    def test_search_read_total_and_archived(self):
        """'total' counts every match beyond the page; archived records only come with active_test=False."""
        partners = self.env['res.partner'].create([{'name': f'MCP Count {i}'} for i in range(3)])
        partners[0].action_archive()
        domain = [['id', 'in', partners.ids]]
        result = self._call('search_read', model='res.partner', domain=domain, limit=1)
        self.assertEqual(result['total'], 2)
        self.assertEqual(len(result['records']), 1)
        result = self._call('search_read', model='res.partner', domain=domain, context={'active_test': False})
        self.assertEqual(result['total'], 3)
        self.assertEqual(len(result['records']), 3)

    def test_call_method_keeps_caller_context(self):
        """The context of the calling environment (language, companies...) survives a call_method call."""
        partner = self.env['res.partner'].create({'name': 'MCP Archived'})
        partner.action_archive()
        result = self.server.with_context(active_test=False)._call_tool('call_method', {
            'model': 'res.partner', 'method': 'search_count', 'args': [[['id', '=', partner.id]]]})
        self.assertEqual(result['content'][0]['text'], '1')

    def test_notes_section_apart_from_instructions(self):
        """The static workflow text and the global notes are available apart and compose the instructions."""
        notes = self.server._notes_section()
        self.assertIn('unlink = delete', notes)
        self.assertEqual(self.server._instructions(), INSTRUCTIONS + notes)

    def test_anthropic_tools(self):
        """Messages API shape: only API fields; the read tools are strict with closed schemas, call_method is not."""
        tools = {tool['name']: tool for tool in self.server._anthropic_tools()}
        # Arayüz araçları (_meta.ui) Messages API listesine girmez: çağıran taraf iframe çizemez.
        self.assertEqual(set(tools), {
            tool['name'] for tool in self.server._tool_definitions() if '_meta' not in tool})
        self.assertNotIn('odoo_show', tools)
        for name, tool in tools.items():
            self.assertLessEqual(set(tool), {'name', 'description', 'input_schema', 'strict'}, name)
            if name in STRICT_TOOLS:
                self.assertTrue(tool['strict'], name)
                self.assertIs(tool['input_schema']['additionalProperties'], False, name)
        self.assertNotIn('strict', tools['call_method'])

    def test_readonly_call(self):
        """Generic reads and @api.readonly methods are read-only; writes and unknown models are not."""
        self.assertTrue(self.server._is_readonly_call('res.partner', 'search_read'))
        self.assertTrue(self.server._is_readonly_call('res.partner', 'search_fetch'))
        self.assertFalse(self.server._is_readonly_call('res.partner', 'write'))
        self.assertFalse(self.server._is_readonly_call('nope.model', 'action_confirm'))

    def test_describe_method(self):
        """describe_method returns the api_doc signature and the method note."""
        info = self._call('describe_method', model='res.partner', method='unlink')
        self.assertIn('signature', info)
        self.assertEqual(info['defined_in'], 'core')
        self.assertIn('Archive instead', info['notes'])

    def test_call_method_round_trip(self):
        """create, write, search_read and unlink work through the generic tools."""
        partner_id = self._call('call_method', model='res.partner', method='create',
                                args=[{'name': 'MCP Test Partner'}])
        self._call('call_method', model='res.partner', method='write',
                   ids=[partner_id], args=[{'phone': '123'}])
        rows = self._call('search_read', model='res.partner',
                          domain=[['id', '=', partner_id]], fields=['name', 'phone'])['records']
        self.assertEqual(rows[0]['phone'], '123')
        self._call('call_method', model='res.partner', method='unlink', ids=[partner_id])
        self.assertFalse(self.env['res.partner'].browse(partner_id).exists())

    def test_private_method_is_a_tool_error(self):
        """Private methods are refused and reported as a tool error, not an exception."""
        result = self.server._call_tool('call_method', {'model': 'res.partner', 'method': '_compute_display_name'})
        self.assertTrue(result['isError'])

    def test_unknown_tool_and_missing_args(self):
        """Protocol-level mistakes raise McpInvalidParams for the -32602 error."""
        with self.assertRaises(McpInvalidParams):
            self.server._call_tool('nope', {})
        with self.assertRaises(McpInvalidParams):
            self.server._call_tool('describe_model', {})

    # ------------------------------------------------------------------
    # MCP Apps / A2UI
    # ------------------------------------------------------------------
    def _a2ui_messages(self, result):
        """Araç sonucunun _meta alanındaki A2UI mesaj listesini döndürür.

        Mesajlar modelin bağlamına girebilen content ve structuredContent içinde yer almamalıdır; content'te
        yalnızca metin özeti bulunur.
        """
        self.assertFalse(result.get('isError'), result['content'][0]['text'])
        self.assertEqual([item['type'] for item in result['content']], ['text'])
        self.assertNotIn('structuredContent', result)
        return result['_meta'][A2UI_META_KEY]

    def _partner_layout(self):
        """Testler için res.partner modeline bir kart düzeni kaydeder: iki alan ve arşivleme butonu."""
        fields = {field.name: field.id for field in self.env['ir.model.fields'].search(
            [('model', '=', 'res.partner'), ('name', 'in', ('name', 'country_id'))])}
        return self.env['mcp.card.layout'].create({
            'model_id': self.env['ir.model']._get_id('res.partner'),
            'field_line_ids': [Command.create({'sequence': index, 'field_id': fields[name]})
                               for index, name in enumerate(('name', 'country_id'))],
            'button_ids': [Command.create(
                {'method': 'action_archive', 'label': 'Archive', 'domain': "[('active', '=', True)]"})],
        })

    def test_ui_tools_are_declared_for_mcp_apps(self):
        """odoo_show modele ve (veriyi yeniden çekebilsin diye) uygulamaya görünür, HTML kaynağına bağlıdır; odoo_action yalnızca uygulamaya görünür."""
        tools = {tool['name']: tool for tool in self.server._tool_definitions()}
        self.assertEqual(tools['odoo_show']['_meta'], {
            'ui': {'resourceUri': UI_RESOURCE_URI, 'visibility': ['model', 'app']}, 'ui/resourceUri': UI_RESOURCE_URI})
        self.assertEqual(tools['odoo_action']['_meta']['ui'], {'visibility': ['app']})

    def test_odoo_show_returns_summary_and_a2ui(self):
        """odoo_show, model için bir metin özeti ve kartları çizen A2UI mesajlarını birlikte döndürür."""
        partner = self.env['res.partner'].create({'name': 'A2UI Partner', 'country_id': self.env.ref('base.tr').id})
        self._partner_layout()
        result = self.server._call_tool('odoo_show', {'model': 'res.partner', 'domain': [['id', '=', partner.id]]})
        messages = self._a2ui_messages(result)
        summary = json.loads(result['content'][0]['text'])
        self.assertEqual(summary['total'], 1)
        self.assertEqual(summary['records'][0]['id'], partner.id)
        self.assertEqual([next(iter(set(message) - {'version'})) for message in messages],
                         ['createSurface', 'updateComponents', 'updateDataModel'])
        card = f'r{partner.id}'
        self.assertEqual(messages[2]['updateDataModel']['value']['records'][card], {
            'display_name': 'A2UI Partner', 'name': 'A2UI Partner', 'country_id': partner.country_id.display_name})
        components = {component['id']: component for component in messages[1]['updateComponents']['components']}
        self.assertEqual(components['list']['children'], [card])
        self.assertEqual(components[f'{card}_b0']['action']['event'], {
            'name': 'odoo_action',
            'context': {'model': 'res.partner', 'res_id': partner.id, 'method': 'action_archive'},
        })
        # Her bileşen kökten erişilebilir olmalıdır; aksi halde işleyici katı doğrulamada mesajı reddeder.
        referenced = {'root'}
        for component in components.values():
            referenced.update(component.get('children', []))
            referenced.add(component.get('child'))
        self.assertLessEqual(set(components), referenced)

    def test_odoo_show_creates_default_layout(self):
        """Düzeni olmayan modelde ilk odoo_show, liste görünümündeki alanlardan otomatik bir düzen oluşturup kaydeder."""
        Layout = self.env['mcp.card.layout']
        self.assertFalse(Layout.search([('model_name', '=', 'res.partner')]))
        partner = self.env['res.partner'].create({'name': 'Plain Partner'})
        messages = self._a2ui_messages(
            self.server._call_tool('odoo_show', {'model': 'res.partner', 'domain': [['id', '=', partner.id]]}))
        layout = Layout.search([('model_name', '=', 'res.partner')])
        self.assertEqual(len(layout), 1)
        names = layout.field_line_ids.mapped('field_id.name')
        self.assertTrue(names)
        self.assertLessEqual(len(names), MAX_DEFAULT_FIELDS)
        self.assertNotIn('display_name', names)
        self.assertFalse(layout.button_ids)
        values = messages[2]['updateDataModel']['value']['records'][f'r{partner.id}']
        self.assertEqual(set(values), {'display_name', *names})
        self.assertEqual(names[0], 'image_128')
        # İkinci çağrı aynı düzeni kullanır, yenisini oluşturmaz.
        self.server._call_tool('odoo_show', {'model': 'res.partner', 'domain': [['id', '=', partner.id]]})
        self.assertEqual(Layout.search_count([('model_name', '=', 'res.partner')]), 1)

    def test_image_field_is_drawn_but_kept_out_of_the_summary(self):
        """Resim alanı kartta Image bileşeniyle ve gömülü veriyle çizilir; asistana giden özete girmez."""
        partner = self.env['res.partner'].create({
            'name': 'With Picture',
            'image_1920': 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==',
        })
        result = self.server._call_tool('odoo_show', {'model': 'res.partner', 'domain': [['id', '=', partner.id]]})
        messages = self._a2ui_messages(result)
        card = f'r{partner.id}'
        self.assertTrue(messages[2]['updateDataModel']['value']['records'][card]['image_128'].startswith('data:image/'))
        images = [component for component in messages[1]['updateComponents']['components']
                  if component['component'] == 'Image']
        self.assertEqual([image['url'] for image in images], [{'path': f'/records/{card}/image_128'}])
        self.assertNotIn('image_128', json.loads(result['content'][0]['text'])['records'][0])

    def test_file_field_is_rejected(self):
        """Resim olmayan bir dosya alanı kart düzenine eklenemez."""
        layout = self.env['mcp.card.layout'].create({'model_id': self.env['ir.model']._get_id('ir.attachment')})
        datas = self.env['ir.model.fields']._get('ir.attachment', 'datas')
        with self.assertRaises(ValidationError):
            layout.field_line_ids = [Command.create({'field_id': datas.id})]

    def _readonly_user(self):
        """Yalnızca MCP Read-only rolüne sahip bir iç kullanıcı oluşturur."""
        return self.env['res.users'].create({
            'name': 'MCP Reader', 'login': 'mcp_reader',
            'group_ids': [Command.set([self.env.ref('base.group_user').id, self.env.ref('bigmcp.group_readonly').id])],
        })

    def test_readonly_user_can_only_read(self):
        """Salt okunur kullanıcı okuma yöntemlerini çağırır; veri değiştirebilecek çağrılar ve kart butonları reddedilir."""
        partner = self.env['res.partner'].create({'name': 'Read Me'})
        self._partner_layout()
        server = self.server.with_user(self._readonly_user())
        self.assertTrue(server._is_readonly_user())
        write = server._call_tool('call_method', {
            'model': 'res.partner', 'method': 'write', 'ids': [partner.id], 'args': [{'name': 'Changed'}]})
        self.assertTrue(write['isError'])
        self.assertIn('read-only', write['content'][0]['text'])
        self.assertEqual(partner.name, 'Read Me')
        read = server._call_tool('call_method', {
            'model': 'res.partner', 'method': 'read', 'ids': [partner.id], 'args': [['name']]})
        self.assertFalse(read.get('isError'), read['content'][0]['text'])
        action = server._call_tool('odoo_action', {'model': 'res.partner', 'res_id': partner.id, 'method': 'action_archive'})
        self.assertTrue(action['isError'])
        self.assertTrue(partner.active)
        # Kartta, çalıştırılamayacak buton gösterilmez.
        messages = self._a2ui_messages(server._call_tool(
            'odoo_show', {'model': 'res.partner', 'domain': [['id', '=', partner.id]]}))
        self.assertNotIn('Button', [c['component'] for c in messages[1]['updateComponents']['components']])

    def test_changes_are_logged(self):
        """Veri değiştiren çağrılar ve reddedilen denemeler kaydedilir; okuma çağrıları kaydedilmez, şifreler maskelenir."""
        Log = self.env['mcp.change.log']
        partner = self.env['res.partner'].create({'name': 'Logged'})
        before = Log.search_count([])
        self.server._call_tool('call_method', {
            'model': 'res.partner', 'method': 'read', 'ids': [partner.id], 'args': [['name']]})
        self.assertEqual(Log.search_count([]), before)
        self.server._call_tool('call_method', {
            'model': 'res.partner', 'method': 'write', 'ids': [partner.id], 'args': [{'name': 'Changed'}]})
        log = Log.search([], limit=1)
        self.assertEqual((log.tool, log.model, log.method, log.is_error), ('call_method', 'res.partner', 'write', False))
        self.assertEqual(log.user_id, self.env.user)
        self.assertIn('Changed', log.arguments)
        self.server._call_tool('call_method', {
            'model': 'res.partner', 'method': 'write', 'ids': [partner.id], 'args': [{'password': 'hunter2'}]})
        self.assertNotIn('hunter2', Log.search([], limit=1).arguments)
        reader = self._readonly_user()
        self.server.with_user(reader)._call_tool('call_method', {
            'model': 'res.partner', 'method': 'write', 'ids': [partner.id], 'args': [{'name': 'Refused'}]})
        log = Log.search([], limit=1)
        self.assertEqual(log.user_id, reader)
        self.assertTrue(log.is_error)

    def test_user_without_mcp_role_is_not_readonly(self):
        """Hiçbir MCP rolü olmayan kullanıcı (ör. araçları doğrudan çağıran bigai kullanıcısı) salt okunur sayılmaz."""
        user = self.env['res.users'].create({
            'name': 'No MCP', 'login': 'no_mcp', 'group_ids': [Command.set([self.env.ref('base.group_user').id])]})
        self.assertFalse(self.server.with_user(user)._is_readonly_user())

    def test_blocked_models_are_refused(self):
        """Başlangıç listesindeki bir model model listesinde görünmez ve araçlar onu reddeder."""
        self.assertIn('ir.config_parameter', self.server._blocked_models())
        result = self.server._call_tool('search_read', {'model': 'ir.config_parameter'})
        self.assertTrue(result['isError'])
        self.assertIn('closed to MCP clients', result['content'][0]['text'])
        models = self._call('list_models', query='ir.config_parameter')
        self.assertNotIn('ir.config_parameter', [name for group in models.values() for name in group])

    def test_blocked_models_setting(self):
        """Ayarlar ekranı kapalı modelleri parametreden okur ve teknik adlarıyla geri yazar; boş liste boş kalır."""
        settings = self.env['res.config.settings'].create({})
        self.assertIn('ir.cron', settings.bigmcp_blocked_model_ids.mapped('model'))
        settings.bigmcp_blocked_model_ids = self.env['ir.model']._get('res.partner')
        settings.execute()
        self.assertEqual(self.server._blocked_models(), {'res.partner'})
        self.env['res.config.settings'].create({'bigmcp_blocked_model_ids': [Command.clear()]}).execute()
        self.assertEqual(self.env['ir.config_parameter'].sudo().get_param('bigmcp.blocked_models'), '')

    def test_layout_form_prefills_fields(self):
        """Yönetici formda modeli seçtiğinde alan satırları otomatik düzenle dolar."""
        form = Form(self.env['mcp.card.layout'])
        form.model_id = self.env['ir.model']._get('res.partner')
        layout = form.save()
        self.assertTrue(layout.field_line_ids)
        self.assertEqual(layout.field_line_ids.mapped('field_id.model'), ['res.partner'] * len(layout.field_line_ids))

    def test_layout_loads_form_buttons(self):
        """"Add Form Buttons" modelin form başlığındaki butonları ekler ve ikinci kez basıldığında yinelemez."""
        layout = self.env['mcp.card.layout'].create({'model_id': self.env['ir.model']._get_id('ir.cron')})
        layout.action_load_form_buttons()
        methods = layout.button_ids.mapped('method')
        self.assertTrue(methods)
        self.assertTrue(all(layout.button_ids.mapped('label')))
        layout.action_load_form_buttons()
        self.assertEqual(layout.button_ids.mapped('method'), methods)

    def test_button_filter_must_be_valid(self):
        """Modelde uygulanamayan bir görünme koşulu kaydedilemez."""
        layout = self._partner_layout()
        with self.assertRaises(ValidationError):
            layout.button_ids.domain = "[('no_such_field', '=', 1)]"

    def test_odoo_show_without_records_and_limit(self):
        """Kayıt yoksa boş liste metni çizilir; limit MAX_SHOWN_RECORDS ile sınırlanır."""
        messages = self._a2ui_messages(
            self.server._call_tool('odoo_show', {'model': 'res.partner', 'domain': [['id', '=', 0]]}))
        components = {component['id']: component for component in messages[1]['updateComponents']['components']}
        self.assertEqual(components['list']['children'], ['empty'])
        messages = self._a2ui_messages(
            self.server._call_tool('odoo_show', {'model': 'ir.model.fields', 'limit': MAX_SHOWN_RECORDS + 20}))
        self.assertEqual(len(messages[2]['updateDataModel']['value']['records']), MAX_SHOWN_RECORDS)

    def test_odoo_action_runs_button_and_refreshes_card(self):
        """odoo_action butonun yöntemini çalıştırır ve yalnızca o kartı, artık geçersiz buton olmadan günceller."""
        partner = self.env['res.partner'].create({'name': 'To Archive'})
        self._partner_layout()
        messages = self._a2ui_messages(self.server._call_tool(
            'odoo_action', {'model': 'res.partner', 'res_id': partner.id, 'method': 'action_archive'}))
        self.assertFalse(partner.active)
        self.assertEqual([next(iter(set(message) - {'version'})) for message in messages],
                         ['updateComponents', 'updateDataModel'])
        ids = [component['id'] for component in messages[0]['updateComponents']['components']]
        self.assertIn(f'r{partner.id}', ids)
        self.assertNotIn(f'r{partner.id}_b0', ids)
        self.assertEqual(messages[1]['updateDataModel']['path'], f'/records/r{partner.id}')

    def test_odoo_action_rejects_methods_that_are_not_buttons(self):
        """Kart düzeninde buton olarak tanımlı olmayan bir yöntem çalıştırılmaz; araç hata sonucu döndürür."""
        partner = self.env['res.partner'].create({'name': 'Keep Me'})
        result = self.server._call_tool(
            'odoo_action', {'model': 'res.partner', 'res_id': partner.id, 'method': 'unlink'})
        self.assertTrue(result['isError'])
        self.assertTrue(partner.exists())

    def test_odoo_action_rejects_buttons_hidden_on_the_record(self):
        """Düzende tanımlı olsa bile, görünme koşulu kayıt için sağlanmayan bir buton çalıştırılmaz."""
        partner = self.env['res.partner'].create({'name': 'Already Archived', 'active': False})
        self._partner_layout()
        result = self.server._call_tool(
            'odoo_action', {'model': 'res.partner', 'res_id': partner.id, 'method': 'action_archive'})
        self.assertTrue(result['isError'])

    def test_ui_resource(self):
        """HTML uygulaması kaynak olarak ilan edilir ve MCP Apps MIME türüyle okunur; bilinmeyen adres reddedilir."""
        self.assertEqual([resource['uri'] for resource in self.server._resource_definitions()],
                         [UI_RESOURCE_URI])
        content = self.server._read_resource(UI_RESOURCE_URI)['contents'][0]
        self.assertEqual(content['mimeType'], UI_MIME_TYPE)
        self.assertIn('<!doctype html>', content['text'].lower())
        # Adres sürümlüdür (Claude adrese göre önbelleğe alır); önceki sürümlerin adresleri de okunabilir.
        self.assertTrue(UI_RESOURCE_URI.endswith('/records.html'))
        for old_uri in ('ui://bigmcp/a2ui', 'ui://bigmcp/a2ui-19.0.2.0.5', 'ui://bigmcp/19.0.2.0.7/records.html'):
            self.assertEqual(self.server._read_resource(old_uri)['contents'][0]['uri'], old_uri)
        # Kaldırılan tanılama ekranının (ui_test) adresi artık okunamaz.
        for unknown_uri in ('ui://bigmcp/unknown', 'ui://bigmcp/19.0.2.0.10/test.html'):
            with self.assertRaises(McpInvalidParams):
                self.server._read_resource(unknown_uri)


@tagged('post_install', '-at_install')
class TestMcpLegacyEndpoint(HttpCase):
    """JSON-RPC transport at /mcp with bearer authentication, legacy era (initialize handshake)."""

    def setUp(self):
        super().setUp()
        user = self.env.ref('base.user_admin')
        self.env.ref('bigmcp.group_user').write({'user_ids': [(4, user.id)]})
        key = self.env['res.users.apikeys'].with_user(user)._generate(None, 'mcp test', False)
        self.headers = {'Authorization': f'Bearer {key}'}

    def _rpc(self, method, params=None, msg_id=1, headers=None):
        """POST one JSON-RPC message and return the HTTP response."""
        payload = {'jsonrpc': '2.0', 'method': method, 'params': params or {}}
        if msg_id is not None:
            payload['id'] = msg_id
        return self.url_open('/mcp', json=payload, headers={**self.headers, **(headers or {})})

    def test_initialize_and_tools_list(self):
        """Handshake returns the protocol version; tools/list advertises call_method."""
        init = self._rpc('initialize').json()['result']
        self.assertEqual(init['protocolVersion'], '2025-06-18')
        self.assertIn('unlink = delete', init['instructions'])
        tools = self._rpc('tools/list').json()['result']['tools']
        self.assertIn('call_method', [t['name'] for t in tools])

    def test_resources(self):
        """El sıkışma kaynak ve arayüz yeteneklerini ilan eder; HTML uygulaması listelenir ve okunur."""
        self.assertEqual(self._rpc('initialize').json()['result']['capabilities'], CAPABILITIES)
        resources = self._rpc('resources/list').json()['result']['resources']
        self.assertEqual([resource['uri'] for resource in resources], [UI_RESOURCE_URI])
        content = self._rpc('resources/read', {'uri': UI_RESOURCE_URI}).json()['result']['contents'][0]
        self.assertEqual(content['mimeType'], UI_MIME_TYPE)
        self.assertEqual(self._rpc('resources/read', {'uri': 'ui://nope'}).json()['error']['code'], -32602)

    def test_initialize_echoes_known_version(self):
        """A known legacy revision is echoed; an unknown one falls back to 2025-06-18."""
        result = self._rpc('initialize', {'protocolVersion': '2025-11-25'}).json()['result']
        self.assertEqual(result['protocolVersion'], '2025-11-25')
        result = self._rpc('initialize', {'protocolVersion': '2024-11-05'}).json()['result']
        self.assertEqual(result['protocolVersion'], '2025-06-18')

    def test_origin_policy(self):
        """Any Origin passes by default; with a list only the listed ones and Odoo's own address do."""
        foreign = {'Origin': 'https://evil.example'}
        self.assertEqual(self._rpc('ping', headers=foreign).status_code, 200)
        self.env['ir.config_parameter'].sudo().set_param('bigmcp.allowed_origins', 'https://claude.ai')
        self.assertEqual(self._rpc('ping', headers=foreign).status_code, 403)
        self.assertEqual(self._rpc('ping', headers={'Origin': self.base_url()}).status_code, 200)
        self.env['ir.config_parameter'].sudo().set_param('bigmcp.allowed_origins', 'https://claude.ai, https://evil.example/')
        self.assertEqual(self._rpc('ping', headers=foreign).status_code, 200)

    def test_tools_call(self):
        """A tool call over HTTP returns MCP content."""
        result = self._rpc('tools/call', {'name': 'list_models', 'arguments': {'query': 'res.users'}}).json()['result']
        self.assertIn('res.users', result['content'][0]['text'])

    def test_odoo_show_screen_data_only_for_ui_sessions(self):
        """Ekran verisi yalnızca initialize'da ekran uzantısını bildiren istemcinin oturumuna gider.

        Oturum kimliği ekran desteğini taşır; uzantıyı bildirmeyen istemci ve kimlik göndermeyen istek
        yalnızca content özetini alır.
        """
        ui_caps = {'capabilities': {'extensions': {UI_EXTENSION: {'mimeTypes': [UI_MIME_TYPE]}}}}
        ui_session = self._rpc('initialize', ui_caps).headers['Mcp-Session-Id']
        plain_session = self._rpc('initialize', {'capabilities': {}}).headers['Mcp-Session-Id']
        self.assertTrue(ui_session.startswith('ui-'))
        self.assertTrue(plain_session.startswith('plain-'))
        params = {'name': 'odoo_show', 'arguments': {'model': 'res.users', 'limit': 1}}
        with_ui = self._rpc('tools/call', params, headers={'Mcp-Session-Id': ui_session}).json()['result']
        self.assertIn(A2UI_META_KEY, with_ui['_meta'])
        for headers in ({'Mcp-Session-Id': plain_session}, None):
            result = self._rpc('tools/call', params, headers=headers).json()['result']
            self.assertNotIn(A2UI_META_KEY, result.get('_meta', {}))
            self.assertIn('"total"', result['content'][0]['text'])

    def test_notification_returns_202(self):
        """Notifications get 202 Accepted and no body."""
        response = self._rpc('notifications/initialized', msg_id=None)
        self.assertEqual(response.status_code, 202)

    def test_unknown_method(self):
        """Unknown JSON-RPC methods return -32601."""
        self.assertEqual(self._rpc('nope').json()['error']['code'], -32601)

    def test_readonly_role_can_connect(self):
        """MCP Read-only rolü uç noktaya bağlanmaya yeter."""
        user = self.env['res.users'].create({
            'name': 'MCP Reader', 'login': 'mcp_reader',
            'group_ids': [Command.set([self.env.ref('base.group_user').id, self.env.ref('bigmcp.group_readonly').id])],
        })
        key = self.env['res.users.apikeys'].with_user(user)._generate(None, 'mcp reader', False)
        response = self._rpc('tools/list', headers={'Authorization': f'Bearer {key}'})
        self.assertEqual(response.status_code, 200)

    def test_without_key_is_unauthorized(self):
        """No bearer header and no session means 401."""
        response = self.url_open('/mcp', json={'jsonrpc': '2.0', 'id': 1, 'method': 'ping'})
        self.assertEqual(response.status_code, 401)


@tagged('post_install', '-at_install')
class TestMcpModernEndpoint(HttpCase):
    """Protocol revision 2026-07-28: per-request _meta, mirrored headers, no handshake."""

    def setUp(self):
        super().setUp()
        user = self.env.ref('base.user_admin')
        self.env.ref('bigmcp.group_user').write({'user_ids': [(4, user.id)]})
        key = self.env['res.users.apikeys'].with_user(user)._generate(None, 'mcp test', False)
        self.auth = {'Authorization': f'Bearer {key}'}

    def _rpc(self, method, params=None, version='2026-07-28', meta=None, headers=None):
        """POST one modern request with the _meta and mirrored headers a conforming client sends; overrides let tests break them."""
        params = dict(params or {})
        params['_meta'] = {META_PROTOCOL_VERSION: version, META_CLIENT_CAPABILITIES: {}} if meta is None else meta
        payload = {'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}
        mirrored = {'MCP-Protocol-Version': version, 'Mcp-Method': method}
        if 'name' in params:
            mirrored['Mcp-Name'] = params['name']
        return self.url_open('/mcp', json=payload, headers={**self.auth, **mirrored, **(headers or {})})

    def test_discover(self):
        """server/discover advertises the version, the tools capability, the instructions and cache hints."""
        response = self._rpc('server/discover')
        self.assertEqual(response.status_code, 200)
        result = response.json()['result']
        self.assertEqual(result['resultType'], 'complete')
        self.assertEqual(result['supportedVersions'], ['2026-07-28'])
        self.assertEqual(result['capabilities'], CAPABILITIES)
        self.assertIn('unlink = delete', result['instructions'])
        self.assertEqual(result['ttlMs'], 10 * 60000)
        self.assertEqual(result['cacheScope'], 'public')
        self.assertEqual(result['_meta'][META_SERVER_INFO]['name'], 'odoo-bigmcp')

    def test_cache_ttl_setting(self):
        """tools/list carries the configured TTL in milliseconds."""
        self.env['ir.config_parameter'].sudo().set_param('bigmcp.cache_ttl_minutes', '3')
        result = self._rpc('tools/list').json()['result']
        self.assertEqual(result['ttlMs'], 180000)
        self.assertIn('call_method', [t['name'] for t in result['tools']])

    def test_resources_read_is_cacheable(self):
        """Modern resources/read sonucu HTML'i ve zorunlu önbellek alanlarını (ttlMs, cacheScope) birlikte taşır."""
        result = self._rpc('resources/read', {'uri': UI_RESOURCE_URI}).json()['result']
        self.assertEqual(result['contents'][0]['mimeType'], UI_MIME_TYPE)
        self.assertEqual(result['ttlMs'], 10 * 60000)
        self.assertEqual(result['cacheScope'], 'public')
        self.assertEqual(result['resultType'], 'complete')

    def test_tools_call(self):
        """A modern tool call returns MCP content tagged as complete."""
        result = self._rpc('tools/call', {'name': 'list_models', 'arguments': {'query': 'res.users'}}).json()['result']
        self.assertEqual(result['resultType'], 'complete')
        self.assertIn('res.users', result['content'][0]['text'])

    def test_unknown_tool_is_invalid_params(self):
        """An unknown tool is a protocol error (-32602) on a 200 response, as in the legacy era."""
        response = self._rpc('tools/call', {'name': 'nope'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['error']['code'], -32602)

    def test_missing_meta_field_is_400(self):
        """A request without clientCapabilities is malformed."""
        response = self._rpc('tools/list', meta={META_PROTOCOL_VERSION: '2026-07-28'})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error']['code'], -32602)

    def test_unsupported_version_lists_supported(self):
        """An unknown version gets -32022 with the supported list, so the client can retry."""
        response = self._rpc('tools/list', version='2099-01-01')
        self.assertEqual(response.status_code, 400)
        error = response.json()['error']
        self.assertEqual(error['code'], -32022)
        self.assertEqual(error['data'], {'supported': ['2026-07-28'], 'requested': '2099-01-01'})

    def test_header_mismatch_is_400(self):
        """A missing or diverging mirrored header is rejected with -32020."""
        response = self._rpc('tools/call', {'name': 'list_models'}, headers={'Mcp-Name': 'other'})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error']['code'], -32020)
        response = self._rpc('tools/list', headers={'Mcp-Method': None})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error']['code'], -32020)

    def test_base64_header_value(self):
        """The base64 sentinel encoding of a header value is decoded before comparison."""
        encoded = '=?base64?' + base64.b64encode(b'list_models').decode() + '?='
        response = self._rpc('tools/call', {'name': 'list_models'}, headers={'Mcp-Name': encoded})
        self.assertEqual(response.status_code, 200)

    def test_unknown_method_is_404(self):
        """ping no longer exists in the modern era: 404 with -32601."""
        response = self._rpc('ping')
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()['error']['code'], -32601)

    def test_odoo_show_screen_data_only_for_ui_clients(self):
        """Ekran uzantısını bildiren istemci A2UI verisini alır; bildirmeyen yalnızca content özetini alır."""
        params = {'name': 'odoo_show', 'arguments': {'model': 'res.users', 'limit': 1}}
        ui_meta = {META_PROTOCOL_VERSION: '2026-07-28',
                   META_CLIENT_CAPABILITIES: {'extensions': {UI_EXTENSION: {'mimeTypes': ['text/html;profile=mcp-app']}}}}
        with_ui = self._rpc('tools/call', params, meta=ui_meta).json()['result']
        self.assertIn(A2UI_META_KEY, with_ui['_meta'])
        without_ui = self._rpc('tools/call', params).json()['result']
        self.assertNotIn(A2UI_META_KEY, without_ui['_meta'])
        self.assertIn('"total"', without_ui['content'][0]['text'])

    def test_log_shows_view_calls(self):
        """Kart ekranının _meta'da işaretlediği çağrı günlükte caller=view, asistanınki caller=- olarak görünür."""
        params = {'name': 'list_models', 'arguments': {'query': 'res.users'}}
        meta = {META_PROTOCOL_VERSION: '2026-07-28', META_CLIENT_CAPABILITIES: {}, 'bigmcp/caller': 'view'}
        with self.assertLogs('odoo.addons.bigmcp.controllers.mcp', level='INFO') as logs:
            self._rpc('tools/call', params, meta=meta)
            self._rpc('tools/call', params)
        lines = [line for line in logs.output if 'MCP request tools/call' in line]
        self.assertIn('caller=view', lines[0])
        self.assertIn('caller=-', lines[1])

    def test_batch_is_rejected(self):
        """Batches are refused as soon as one message is modern."""
        meta = {META_PROTOCOL_VERSION: '2026-07-28', META_CLIENT_CAPABILITIES: {}}
        payload = [{'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list', 'params': {'_meta': meta}}]
        response = self.url_open('/mcp', json=payload, headers=self.auth)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error']['code'], -32600)


@tagged('post_install', '-at_install')
class TestMcpCardPreview(HttpCase):
    """Kart düzeninin Odoo içindeki önizleme sayfası."""

    def test_preview_page(self):
        """Önizleme sayfası yöneticiye düzenin A2UI mesajlarını ve kart ekranını verir; olmayan düzen 404 döner."""
        layout = self.env['mcp.card.layout'].create({'model_id': self.env['ir.model']._get_id('res.partner')})
        self.authenticate('admin', 'admin')
        response = self.url_open(f'/bigmcp/card_preview/{layout.id}')
        self.assertEqual(response.status_code, 200)
        self.assertIn('createSurface', response.text)
        self.assertIn('/bigmcp/static/a2ui/index.html', response.text)
        self.assertEqual(self.url_open('/bigmcp/card_preview/0').status_code, 404)
