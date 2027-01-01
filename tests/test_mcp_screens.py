# -*- coding: utf-8 -*-
import copy
import json

from odoo.tests import tagged

from .common import McpCase, McpScreen


@tagged('post_install', '-at_install')
class TestMcpScreens(McpCase):
    """Sohbet içindeki ekranlar: kullanıcının tıklamaları McpScreen ile taklit edilir, sonuç Odoo'daki kayıtlardan denetlenir."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partners = cls.env['res.partner'].create([{'name': f'Screen {letter}', 'phone': '1'} for letter in 'ABC'])
        cls.partner = cls.partners[0]
        cls.card = f'res-partner-{cls.partner.id}'

    def _show(self, records, server=None, **arguments):
        """Kayıtları odoo_show ile açar ve ekranı döndürür."""
        screen = McpScreen(self, server)
        screen.call('odoo_show', model=records._name, domain=[['id', 'in', records.ids]], **arguments)
        return screen

    def _error_of(self, screen, event):
        """Ekrandaki bir olayın hata vermesini bekler ve hata metnini döndürür."""
        return self._error(event['name'], screen.server, **screen.arguments(event))

    # ------------------------------------------------------------------
    # Tablo
    # ------------------------------------------------------------------
    def test_table_sorting_and_pages(self):
        """Tablo sıralama ve başlangıç değişince istenen sayfayı getirir."""
        screen = self._show(self.partners, limit=2, order='name')
        table = screen.components['records_list']
        self.assertEqual((table['component'], table['total']), ('RecordTable', 3))
        self.assertEqual([row['resId'] for row in table['rows']], self.partners[:2].ids)
        screen.data['page']['records'] = {'order': 'name desc', 'offset': 2}
        screen.press('list_page')
        self.assertEqual([row['resId'] for row in screen.components['records_list']['rows']], self.partner.ids)

    def test_bulk_action_reports_each_failure(self):
        """Toplu işlemde bir kaydın hatası diğerlerini durdurmaz ve sonuçta adıyla yazar."""
        screen = self._show(self.partners)
        self.partners[1].action_archive()
        screen.data['bulk'] = {'records': {'method': 'action_archive', 'res_ids': self.partners.ids}}
        text = screen.press('odoo_bulk_action')
        self.assertEqual(self.partners.mapped('active'), [False, False, False])
        self.assertIn('Screen B', text)
        self.assertNotIn('Screen A:', text)
        self.assertIn('2 of 3', screen.data['notice']['records'])

    def test_button_leaves_the_card(self):
        """Çalıştırılan buton artık geçerli değilse karttan kalkar."""
        screen = self._show(self.partner)
        screen.press('odoo_action', method='action_archive')
        self.assertFalse(self.partner.active)
        self.assertIsNone(screen.find('odoo_action', method='action_archive'))

    # ------------------------------------------------------------------
    # Karttan düzenleme
    # ------------------------------------------------------------------
    def test_edit_fields_and_lines(self):
        """Karttaki form alanı ve satırları değiştirir, ekler, siler; aynı form ikinci kez gönderilirse satır yinelenmez."""
        kept, removed = self.env['res.partner'].create([
            {'name': 'Kept', 'phone': '1', 'parent_id': self.partner.id}, {'name': 'Removed', 'parent_id': self.partner.id}])
        screen = self._show(self.partner)
        screen.press('edit_record')
        form = screen.data['edit'][self.card]['form']
        self.assertEqual((form['name'], form['phone']), ('Screen A', '1'))
        form['phone'] = '555'
        new_line = copy.deepcopy(screen.components[f'{self.card}_form_child_ids']['newRow'])
        new_line['cells']['name'] = 'Added'
        form['child_ids'] = [row for row in form['child_ids'] if row['id'] != removed.id] + [new_line]
        next(row for row in form['child_ids'] if row['id'] == kept.id)['cells']['phone'] = '777'
        save = screen.find('save_record')
        screen.fire(save)
        self.partner.invalidate_recordset()
        self.assertEqual((self.partner.name, self.partner.phone), ('Screen A', '555'))
        self.assertEqual(sorted(self.partner.child_ids.mapped('name')), ['Added', 'Kept'])
        self.assertEqual(kept.phone, '777')
        self.assertFalse(removed.exists())
        self.assertIn('already saved', screen.fire(save))
        self.assertEqual(len(self.partner.child_ids), 2)

    def test_edit_conflict_writes_nothing(self):
        """Form açıkken aynı alanı başkası değiştirdiyse onun değeri ezilmez."""
        screen = self._show(self.partner)
        screen.press('edit_record')
        self.partner.phone = '999'
        screen.data['edit'][self.card]['form']['phone'] = '555'
        self.assertIn('Someone else changed', self._error_of(screen, screen.find('save_record')))
        self.assertEqual(self.partner.phone, '999')

    def test_readonly_role_cannot_change_from_the_view(self):
        """Salt okunur kullanıcının kartında düzenleme ve butonlar yoktur; araçlar doğrudan çağrılsa da reddedilir."""
        server = self.env['mcp.server'].with_user(self.reader)
        screen = self._show(self.partner, server)
        self.assertIsNone(screen.find('edit_record'))
        self.assertIsNone(screen.find('odoo_action'))
        target = {'model': 'res.partner', 'res_id': self.partner.id}
        for tool, arguments in [
            ('edit_record', target),
            ('save_record', {**target, 'form': {'phone': '5'}, 'original': {'phone': '1'}}),
            ('odoo_action', {**target, 'method': 'action_archive'}),
            ('odoo_bulk_action', {'model': 'res.partner', 'res_ids': self.partner.ids, 'method': 'action_archive', 'slot': 'records'}),
            ('create_with_form', {'model': 'res.partner', 'fields': ['name']}),
            ('submit_form', {'model': 'res.partner', 'form_id': 'x', 'form': {'name': 'Refused'}, 'hidden': {}}),
            ('add_note', {**target, 'text': 'x'}),
            ('update_records', {'model': 'res.partner', 'records': [{'id': self.partner.id, 'values': {'phone': '5'}}]}),
        ]:
            with self.subTest(tool=tool):
                self.assertIn('read-only', self._error(tool, server, **arguments))
        self.assertEqual((self.partner.phone, self.partner.active), ('1', True))

    # ------------------------------------------------------------------
    # Yeni kayıt formu
    # ------------------------------------------------------------------
    def test_create_with_form(self):
        """Form açılınca kayıt oluşmaz; Kaydet bir kez oluşturur ve formda gösterilemeyen değerleri de yazar."""
        Partner = self.env['res.partner']
        domain = [('name', '=', 'Form Partner')]
        screen = McpScreen(self)
        screen.call('create_with_form', model='res.partner', fields=['phone'],
                    values={'name': 'Form Partner', 'child_ids': [[0, 0, {'name': 'Form Kid'}]]})
        self.assertFalse(Partner.search(domain))
        screen.data['form']['phone'] = '42'
        save = screen.find('submit_form')
        arguments = screen.arguments(save)
        screen.fire(save)
        partner = Partner.search(domain)
        self.assertEqual((partner.phone, partner.child_ids.name), ('42', 'Form Kid'))
        self.assertEqual(partner.create_uid, self.user)
        self.assertIn('already saved', screen.call('submit_form', **arguments))
        self.assertEqual(Partner.search_count(domain), 1)

    def test_create_form_refuses_unknown_fields(self):
        """Modelde olmayan ya da formda sorulamayan alan, form açılmadan bildirilir."""
        self.assertIn('no_such_field', self._error('create_with_form', model='res.partner', fields=['no_such_field']))
        self.assertIn('child_ids', self._error('create_with_form', model='res.partner', fields=['child_ids']))

    # ------------------------------------------------------------------
    # Özet
    # ------------------------------------------------------------------
    def test_summary_opens_the_records_behind_a_group(self):
        """Özetin rakamlarını Odoo hesaplar; gruba tıklanınca tam o grubun kayıtları açılır."""
        self.partners[:2].is_company = True
        screen = McpScreen(self)
        result = json.loads(screen.call('odoo_summary', title='Partners', blocks=[
            {'model': 'res.partner', 'domain': [['id', 'in', self.partners.ids]], 'groupby': 'is_company'}]))
        block = result['blocks'][0]
        self.assertEqual(block['total'], {'__count': 3})
        self.assertEqual([group['__count'] for group in block['groups']], [2, 1])
        screen.fire(screen.components['block0_table']['rows'][0]['action']['event'])
        self.assertEqual({row['resId'] for row in screen.components['block0_records_list']['rows']}, set(self.partners[:2].ids))

    def test_summary_refuses_bad_blocks(self):
        """Bilinmeyen ölçü, gruplama alanı ya da anahtar sessizce atlanmaz."""
        for block, problem in [({'measures': ['nope:sum']}, 'nope'), ({'groupby': 'nope'}, 'nope'), ({'colour': 1}, 'colour')]:
            with self.subTest(block=block):
                self.assertIn(problem, self._error('odoo_summary', title='x', blocks=[{'model': 'res.partner', **block}]))

    # ------------------------------------------------------------------
    # Odoo pencereleri
    # ------------------------------------------------------------------
    def test_window_runs_once(self):
        """Butonun açtığı pencere kartta doldurulur, zorunlu alanlar sorulur ve pencere yalnızca bir kez çalışır."""
        self._create_layout('ir.model', [], [{'method': 'base.act_menu_create', 'label': 'Create Menu'}])
        model = self.env['ir.model']._get('res.partner')
        # Menü oluşturma penceresi sistem yöneticisine açıktır.
        screen = self._show(model, self.env['mcp.server'].with_user(self._create_user('mcp_system', 'base.group_system')))
        screen.press('odoo_action', method='base.act_menu_create')
        run = screen.find('run_wizard')
        Menu = self.env['ir.ui.menu']
        self.assertIn('Please fill in', self._error_of(screen, run))
        screen.data['wizard'][f'ir-model-{model.id}']['form'].update(
            name='MCP Test Menu', menu_id=[str(self.env.ref('base.menu_administration').id)])
        screen.fire(run)
        menu = Menu.search([('name', '=', 'MCP Test Menu')])
        self.assertEqual(menu.action.res_model, 'res.partner')
        self.assertIsNone(screen.find('run_wizard'))
        self.assertIn('already used', self._error_of(screen, run))
        self.assertEqual(Menu.search_count([('name', '=', 'MCP Test Menu')]), 1)

    def test_window_token_belongs_to_one_user(self):
        """Başka kullanıcı için imzalanmış ya da değiştirilmiş pencere bilgisi kabul edilmez."""
        self._create_layout('ir.model', [], [{'method': 'base.act_menu_create', 'label': 'Create Menu'}])
        model = self.env['ir.model']._get('res.partner')
        owner, other = (self.env['mcp.server'].with_user(self._create_user(login, 'base.group_system')) for login in ('mcp_a', 'mcp_b'))
        screen = self._show(model, owner)
        screen.press('odoo_action', method='base.act_menu_create')
        arguments = screen.arguments(screen.find('run_wizard'))
        self.assertIn('expired', self._error('run_wizard', other, **arguments))
        self.assertIn('expired', self._error('run_wizard', owner, **{**arguments, 'token': f"{arguments['token'][:-4]}AAAA"}))

    # ------------------------------------------------------------------
    # Notlar ve aktiviteler
    # ------------------------------------------------------------------
    def test_notes_and_activities(self):
        """Karttan not yazılır, aktivite planlanır ve tamamlanır."""
        if 'mail.activity.type' not in self.env:
            self.skipTest("needs the mail module")
        screen = self._show(self.partner)
        screen.press('record_notes')
        screen.data['notes'][self.card]['text'] = 'Called the customer'
        screen.press('add_note')
        note = self.partner.message_ids[0]
        self.assertIn('Called the customer', note.body)
        self.assertEqual((note.author_id, note.subtype_id.internal), (self.user.partner_id, True))
        screen.data['notes'][self.card]['activity'].update(
            activity_type_id=[str(self.env.ref('mail.mail_activity_data_todo').id)], summary='Send the offer')
        screen.press('schedule_activity')
        self.partner.invalidate_recordset()
        self.assertEqual(self.partner.activity_ids.mapped('summary'), ['Send the offer'])
        self.assertEqual(self.partner.activity_ids.user_id, self.user)
        screen.press('complete_activity')
        self.partner.invalidate_recordset()
        self.assertFalse(self.partner.activity_ids)
