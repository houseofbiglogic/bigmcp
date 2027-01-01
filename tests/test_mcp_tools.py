# -*- coding: utf-8 -*-
from odoo.tests import tagged

from .common import McpCase


@tagged('post_install', '-at_install')
class TestMcpRecordTools(McpCase):
    """Asistanın kayıt araçları: ayrı yazma araçları, farklı değerlerle güncelleme, yetki bilgisi, işlemler ve geçmiş."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partners = cls.env['res.partner'].create([
            {'name': 'MCP First', 'phone': '100'}, {'name': 'MCP Second', 'phone': '200'}])
        cls.first, cls.second = cls.partners
        # Oluşturma ile sonraki değişiklikler ayrı izlensin diye Odoo'nun bekleyen alan takibi burada bitirilir.
        cls.env.flush_all()
        cls.env.cr.flush()

    # ------------------------------------------------------------------
    # Ayrı yazma araçları
    # ------------------------------------------------------------------
    def test_write_tools_round_trip(self):
        """Oluşturma, değiştirme ve silme kendi araçlarıyla yapılır; değişiklik kaydında çalışan ORM yöntemi yazar."""
        Log = self.env['mcp.change.log']
        before = Log.search([], limit=1).id or 0
        ids = self._call('create_records', model='res.partner', values=[{'name': 'Tool A'}, {'name': 'Tool B'}])
        partners = self.env['res.partner'].browse(ids)
        self.assertEqual(partners.mapped('name'), ['Tool A', 'Tool B'])
        self._call('update_records', model='res.partner', ids=ids, values={'phone': '42'})
        self.assertEqual(partners.mapped('phone'), ['42', '42'])
        self._call('delete_records', model='res.partner', ids=ids)
        self.assertFalse(partners.exists())
        logs = Log.search([('id', '>', before)], order='id')
        self.assertEqual(logs.mapped('method'), ['create', 'write', 'unlink'])
        self.assertEqual(logs.user_id, self.user)

    def test_call_method_sends_to_the_right_tool(self):
        """Kendi aracı olan yöntemler call_method ile çalışmaz; hata doğru aracın adını verir."""
        for method, tool in [('unlink', 'delete_records'), ('write', 'update_records'), ('web_save', 'update_records'),
                             ('create', 'create_records'), ('search_count', 'call_read_method')]:
            with self.subTest(method=method):
                self.assertIn(tool, self._error('call_method', model='res.partner', method=method, ids=self.first.ids))
        self.assertTrue(self.first.exists())

    def test_read_method_refuses_changes(self):
        """Salt okunur ilan edilen araç, veri değiştirebilecek bir yöntemi çalıştırmaz."""
        self.assertIn('delete_records', self._error(
            'call_read_method', model='res.partner', method='unlink', ids=self.first.ids))
        self.assertIn('call_method', self._error(
            'call_read_method', model='res.partner', method='action_archive', ids=self.first.ids))
        self.assertTrue(self.first.active)
        self.assertEqual(self._call(
            'call_read_method', model='res.partner', method='search_count', args=[[['id', 'in', self.partners.ids]]]), 2)

    def test_missing_records_are_reported(self):
        """Boş ve artık var olmayan kimlikler sessizce başarılı sayılmaz."""
        gone = self.env['res.partner'].create({'name': 'Gone'})
        gone_id = gone.id
        gone.unlink()
        self.assertIn('empty', self._error('delete_records', model='res.partner', ids=[]))
        self.assertIn(str(gone_id), self._error(
            'update_records', model='res.partner', ids=[self.first.id, gone_id], values={'phone': '1'}))
        self.assertEqual(self.first.phone, '100')

    # ------------------------------------------------------------------
    # Her kayda farklı değer
    # ------------------------------------------------------------------
    def test_update_each_record(self):
        """'records' her kayda kendi değerini yazar."""
        self._call('update_records', model='res.partner', records=[
            {'id': self.first.id, 'values': {'phone': '111'}}, {'id': self.second.id, 'values': {'phone': '222'}}])
        self.assertEqual(self.partners.mapped('phone'), ['111', '222'])

    def test_update_each_is_all_or_nothing(self):
        """Bir kayıt reddedilirse hata onun kimliğini verir ve önceki kayıtlar da değişmemiş olur."""
        error = self._error('update_records', model='res.partner', records=[
            {'id': self.first.id, 'values': {'phone': '111'}},
            {'id': self.second.id, 'values': {'parent_id': self.second.id}}])
        self.assertIn(f'Record {self.second.id} was refused', error)
        self.partners.invalidate_recordset()
        self.assertEqual(self.first.phone, '100')
        self.assertFalse(self.second.parent_id)

    def test_update_arguments(self):
        """Karışık, eksik ya da bozuk güncelleme çağrıları hiçbir şey yazmadan reddedilir."""
        item = {'id': self.first.id, 'values': {'phone': '111'}}
        for arguments in [
            {},
            {'ids': self.first.ids},
            {'values': {'phone': '111'}},
            {'ids': self.first.ids, 'values': {'phone': '111'}, 'records': [item]},
            {'records': []},
            {'records': [item, item]},
            {'records': [{'id': str(self.first.id), 'values': {'phone': '111'}}]},
            {'records': [{'id': self.first.id, 'phone': '111'}]},
        ]:
            with self.subTest(arguments=arguments):
                self._error('update_records', model='res.partner', **arguments)
                self.assertEqual(self.first.phone, '100')

    # ------------------------------------------------------------------
    # Yetki bilgisi
    # ------------------------------------------------------------------
    def test_describe_model_access(self):
        """describe_model yetkiyi kullanıcıya göre söyler; salt okunur MCP kullanıcısında Odoo hakkı olsa da hepsi kapalıdır."""
        def access(user):
            return self._call('describe_model', self.env['mcp.server'].with_user(user), model='res.partner',
                              include_fields=False, include_methods=False)['access']

        everything = {'create': True, 'update': True, 'delete': True}
        nothing = dict.fromkeys(everything, False)
        self.assertEqual(access(self.user), everything)
        self.assertTrue(self.env['res.partner'].with_user(self.reader).has_access('write'))
        self.assertEqual(access(self.reader), nothing)
        self.assertEqual(access(self._create_user('mcp_no_contacts', 'bigmcp.group_user')), nothing)

    # ------------------------------------------------------------------
    # Yapılabilecek işlemler
    # ------------------------------------------------------------------
    def test_record_actions(self):
        """Yalnızca kullanıcının o anda formda gördüğü butonlar döner; onay sorusu ve pencerenin context'i de verilir."""
        result = self._call('record_actions', model='res.partner', res_id=self.first.id)
        self.assertEqual(result, {'record': 'MCP First', 'actions': [
            {'label': 'Archive', 'method': 'action_archive', 'confirm': 'Archive it?'},
            {'label': 'Add menu', 'window': 'wizard.ir.model.menu.create', 'context': {
                'default_name': 'MCP First', 'active_model': 'res.partner', 'active_id': self.first.id,
                'active_ids': self.first.ids, 'model_id': self.first.id}},
        ]})
        self._call('call_method', model='res.partner', method='action_archive', ids=self.first.ids)
        result = self._call('record_actions', model='res.partner', res_id=self.first.id)
        self.assertEqual([action['label'] for action in result['actions']], ['Restore', 'Add menu'])

    def test_record_actions_follow_groups(self):
        """Bir gruba özel buton yalnızca o grubun kullanıcısına döner."""
        admin = self._create_user('mcp_system', 'base.group_system')
        result = self._call('record_actions', self.env['mcp.server'].with_user(admin), model='res.partner', res_id=self.first.id)
        self.assertIn('Admin only', [action['label'] for action in result['actions']])

    def test_unreadable_record_gives_nothing_away(self):
        """Kayıt kuralının kapattığı bir kaydın ne işlemleri ne de geçmişi okunabilir."""
        self.first.phone = '987654'
        self.env.cr.flush()
        self.env['ir.rule'].create({
            'name': 'hide one partner', 'model_id': self.env['ir.model']._get_id('res.partner'),
            'domain_force': f"[('id', '!=', {self.first.id})]"})
        for tool in ('record_actions', 'record_history'):
            with self.subTest(tool=tool):
                self.assertNotIn('987654', self._error(tool, model='res.partner', res_id=self.first.id))

    # ------------------------------------------------------------------
    # Değişiklik geçmişi
    # ------------------------------------------------------------------
    def _change_phone(self, value):
        """Telefonu MCP kullanıcısı olarak değiştirir ve Odoo'nun değişikliği geçmişe yazmasını sağlar."""
        self._call('update_records', model='res.partner', ids=self.first.ids, values={'phone': value})
        self.env.flush_all()
        self.env.cr.flush()

    def test_record_history(self):
        """Geçmiş en yeniden eskiye, kim ve eski/yeni değerle döner; sistem yöneticisi olmayan kullanıcı da görebilir."""
        if 'mail.tracking.value' not in self.env:
            self.skipTest("needs the mail module")
        self.assertFalse(self.env['mail.tracking.value'].with_user(self.user).has_access('read'))
        self._change_phone('300')
        self._change_phone('400')
        result = self._call('record_history', model='res.partner', res_id=self.first.id, field='phone')
        self.assertIn('phone', result['tracked_fields'])
        self.assertEqual(result['total'], 2)
        self.assertEqual([(change['field'], change['old'], change['new'], change['user']) for change in result['changes']],
                         [('phone', '300', '400', 'mcp_user'), ('phone', '100', '300', 'mcp_user')])
        limited = self._call('record_history', model='res.partner', res_id=self.first.id, field='phone', limit=1)
        self.assertEqual((limited['total'], len(limited['changes'])), (2, 1))
        other = self._call('record_history', model='res.partner', res_id=self.second.id)
        self.assertEqual(other['changes'], [])

    def test_history_hides_fields_the_user_cannot_read(self):
        """Kullanıcının okuyamadığı bir alanın eski ve yeni değeri geçmişte de görünmez."""
        if 'mail.tracking.value' not in self.env:
            self.skipTest("needs the mail module")
        self._change_phone('300')
        self.patch(self.env['res.partner']._fields['phone'], 'groups', 'base.group_system')
        result = self._call('record_history', model='res.partner', res_id=self.first.id, field='phone')
        self.assertEqual((result['total'], result['changes']), (0, []))

    def test_model_without_history(self):
        """Geçmiş tutmayan modelde araç boş liste yerine açıklayıcı bir hata verir."""
        self.assertIn('no change history', self._error(
            'record_history', model='res.country', res_id=self.env.ref('base.tr').id))
