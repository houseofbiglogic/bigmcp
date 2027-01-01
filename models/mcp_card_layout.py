# -*- coding: utf-8 -*-
from lxml import etree

from odoo import api, fields, models
from odoo.fields import Command

# Kartta gösterilebilen alan türleri; mcp.a2ui._display_value bunların her birini metne çevirebilir.
# HTML küçük bir karta sığmadığı için dışarıda bırakılır. 'one2many' kartın içinde küçük bir satır tablosu olarak
# çizilir (ör. sipariş satırları). 'binary' yalnızca resim alanları (fields.Image) içindir; düz dosya alanları
# mcp.card.layout.field kaydedilirken reddedilir.
CARD_FIELD_TYPES = (
    'char', 'text', 'integer', 'float', 'monetary', 'boolean', 'date', 'datetime', 'selection',
    'many2one', 'many2many', 'one2many', 'binary',
)
# Otomatik düzende, modelde varsa kartın en üstüne konan küçük resim alanı (kontak, ürün, çalışan...).
DEFAULT_IMAGE_FIELD = 'image_128'
# Otomatik düzende kartın en altına eklenen satır alanları. Diğer modellerde satırları yönetici ekler: hangi one2many
# alanının kartta işe yarayacağı modelden anlaşılmaz (ör. bir kişinin onlarca satır alanı vardır).
DEFAULT_LINE_FIELDS = {
    'sale.order': 'order_line',
    'purchase.order': 'order_line',
    'account.move': 'invoice_line_ids',
    'stock.picking': 'move_ids',
}
# Otomatik oluşturulan bir düzene en fazla bu kadar alan konur; yönetici sonradan ekleyip çıkarabilir.
MAX_DEFAULT_FIELDS = 6
# Düzen otomatik oluşturulurken kendiliğinden eklenen butonlar: yöntem adı ve butonun görüneceği kayıtların domain'i.
# Bunların dışındaki butonları yönetici "Add Form Buttons" ile ya da elle ekler, çünkü buton veri değiştirir.
DEFAULT_BUTTONS = {
    'sale.order': [{'method': 'action_confirm', 'domain': "[('state', 'in', ('draft', 'sent'))]"}],
}


class McpCardLayout(models.Model):
    """Bir modelin kayıtlarının gömülü kart ekranında (odoo_show) nasıl gösterileceğini tanımlar.

    Her modelin en fazla bir düzeni vardır: kartta sırayla gösterilecek alanlar ve kayıt üzerinde
    çalıştırılabilecek butonlar. Düzen iki yoldan kendiliğinden oluşur: yönetici formda modeli
    seçtiğinde (onchange) ve odoo_show aracı düzeni olmayan bir modelde ilk kez çağrıldığında
    (_get_or_create). İki durumda da alanlar modelin liste görünümünden alınır; yönetici yalnızca
    ekleme, çıkarma ve sıralama yapar.
    """
    _name = 'mcp.card.layout'
    _description = 'MCP Card Layout'
    _rec_name = 'model_id'
    _order = 'model_name, id'

    model_id = fields.Many2one(
        comodel_name='ir.model', string="Model", required=True, ondelete='cascade',
        domain=[('transient', '=', False)])
    model_name = fields.Char(related='model_id.model', string="Model Name", store=True)
    field_line_ids = fields.One2many(
        comodel_name='mcp.card.layout.field', inverse_name='layout_id', string="Fields", copy=True)
    button_ids = fields.One2many(
        comodel_name='mcp.card.layout.button', inverse_name='layout_id', string="Buttons", copy=True)

    _model_uniq = models.Constraint('unique(model_id)', "A model can have only one card layout.")

    @api.onchange('model_id')
    def _onchange_model_id(self):
        """Formda model seçildiğinde (ya da değiştirildiğinde) alan ve buton satırlarını otomatik düzenle doldurur.

        Böylece yönetici düzeni sıfırdan kurmaz; hazır gelen satırlardan istemediğini siler, eksik
        gördüğünü ekler. Model değişince önceki modelin satırları geçersiz kaldığı için temizlenir.
        """
        self.field_line_ids = [Command.clear()]
        self.button_ids = [Command.clear()]
        if self.model_name in self.env:
            self.update(self._default_values(self.model_name))

    def action_preview(self):
        """Düzenin önizleme sayfasını yeni sekmede açar (formdaki "Preview" butonu).

        Sayfa, modelin ilk kayıtlarını Claude'daki gömülü kart ekranının aynısıyla çizer
        (controllers/card_preview.py). Buton kaydı önce kaydettiği için görünen, düzenin son halidir.
        """
        self.ensure_one()
        return {'type': 'ir.actions.act_url', 'url': f'/bigmcp/card_preview/{self.id}', 'target': 'new'}

    def action_load_form_buttons(self):
        """Modelin form görünümünün başlığındaki (header) butonları, düzende henüz olmayanlar için buton satırı olarak ekler.

        Formdaki "Add Form Buttons" butonu çağırır. Eklenen satırların görünme koşulu (domain) boştur,
        yani buton her kayıtta görünür; yönetici istemediği satırları siler ve gerekenlere koşul verir.
        """
        self.ensure_one()
        existing = set(self.button_ids.mapped('method'))
        labels = self._form_button_labels(self.model_name)
        self._create_buttons([{'method': method} for method in labels if method not in existing], labels)

    # ------------------------------------------------------------------
    # Otomatik düzen
    # ------------------------------------------------------------------
    @api.model
    def _get_or_create(self, model_name):
        """Modelin düzenini döndürür; yoksa otomatik düzeni oluşturup kaydeder.

        odoo_show aracı sudo ile çağırır: bağlanan MCP kullanıcısının düzen oluşturma yetkisi yoktur,
        ama ilk kullanımda oluşan düzenin yönetici ekranında görünüp düzeltilebilmesi istenir.
        """
        layout = self.search([('model_name', '=', model_name)])
        if not layout:
            layout = self.create({
                'model_id': self.env['ir.model']._get_id(model_name),
                'field_line_ids': self._default_values(model_name)['field_line_ids'],
            })
            layout._create_buttons(DEFAULT_BUTTONS.get(model_name, []), layout._form_button_labels(model_name))
        return layout

    @api.model
    def _default_values(self, model_name):
        """Formdaki onchange için otomatik düzenin alan ve buton satırlarını x2many komutları olarak döndürür.

        Buton etiketleri burada yalnızca geçerli dilde verilir; kayıt oluştuktan sonraki yollar
        (_create_buttons) etiketi kurulu tüm dillerde yazar.
        """
        labels = self._form_button_labels(model_name)
        lang = self.env.lang or 'en_US'
        return {
            'field_line_ids': [
                Command.create({'sequence': index, 'field_id': field_id})
                for index, field_id in enumerate(self._default_field_ids(model_name))],
            'button_ids': [
                Command.create({**button, 'label': labels[button['method']].get(lang) or button['method']})
                for button in DEFAULT_BUTTONS.get(model_name, []) if button['method'] in labels],
        }

    @api.model
    def _default_field_ids(self, model_name):
        """Modelin liste görünümünde görünen ilk alanların ir.model.fields kimliklerini, görünümdeki sırayla döndürür.

        Liste görünümü, modelin geliştiricisinin "bir bakışta görülmesi gereken" dediği alanlardır;
        kart için de en iyi başlangıç odur. Şunlar atlanır: gizli ya da isteğe bağlı kapalı sütunlar,
        kartta gösterilemeyen türler, bir gruba özel alanlar (her kullanıcı okuyamaz) ve kaydın adını
        taşıyan alan (kart başlığı zaten display_name'dir). Görünüm sudo ile okunur ki sonuç, düzeni
        ilk tetikleyen kullanıcının yetkilerine göre değişmesin.
        Liste görünümlerinde resim ve satırlar bulunmaz; modelin DEFAULT_IMAGE_FIELD adlı bir resim alanı varsa
        kartın en üstüne, DEFAULT_LINE_FIELDS'te tanımlı satır alanı varsa en altına o konur.
        """
        Model = self.env[model_name].sudo()
        arch = etree.fromstring(Model.get_view(view_type='list')['arch'])
        image = Model._fields.get(DEFAULT_IMAGE_FIELD)
        names = [DEFAULT_IMAGE_FIELD] if isinstance(image, fields.Image) and not image.groups else []
        for node in arch.iterchildren('field'):
            name = node.get('name')
            field = Model._fields.get(name)
            hidden = (node.get('column_invisible') in ('1', 'True') or node.get('invisible') in ('1', 'True')
                      or node.get('optional') == 'hide')
            if (field is None or hidden or field.type not in CARD_FIELD_TYPES or field.type in ('binary', 'one2many')
                    or field.groups or name in names or name in (Model._rec_name, 'display_name')):
                continue
            names.append(name)
            if len(names) == MAX_DEFAULT_FIELDS:
                break
        if DEFAULT_LINE_FIELDS.get(model_name) in Model._fields:
            names.append(DEFAULT_LINE_FIELDS[model_name])
        field_ids = {
            field.name: field.id for field in self.env['ir.model.fields'].sudo().search(
                [('model', '=', model_name), ('name', 'in', names)])}
        return [field_ids[name] for name in names if name in field_ids]

    @api.model
    def _form_button_labels(self, model_name):
        """Modelin form başlığındaki butonları {yöntem adı: {dil kodu: etiket}} olarak döndürür.

        Etiketi olan iki tür buton alınır: bir Python yöntemi çağıran (type="object", adı "_" ile başlamayan) ve bilgi
        isteyen bir pencere açan (type="action", ör. faturalama ya da kaybetme nedeni penceresi). İkincisinin
        "yöntemi" pencere eyleminin dış kimliğidir ve noktasından tanınır (bkz. mcp.wizard._run_button). Etiketler kurulu her dil için ayrı okunur; böylece kart, kullanıcı hangi dilde
        çalışıyorsa butonu o dilde gösterebilir.
        """
        labels = {}
        for lang, _name in self.env['res.lang'].get_installed():
            arch = etree.fromstring(
                self.env[model_name].sudo().with_context(lang=lang).get_view(view_type='form')['arch'])
            for node in arch.xpath("//header//button[@type='object' or @type='action'][@string]"):
                method = node.get('name')
                if node.get('type') == 'action':
                    method = self._wizard_action_xmlid(method)
                if method and not method.startswith('_'):
                    labels.setdefault(method, {}).setdefault(lang, node.get('string'))
        return labels

    @api.model
    def _wizard_action_xmlid(self, action_id):
        """Görünümdeki eylem kimliğinin dış kimliğini döndürür; eylem bilgi isteyen bir pencere açmıyorsa None döner.

        Listeye ya da rapora götüren butonlar kartta bir işe yaramadığı için alınmaz. Veritabanı kimliği yerine dış
        kimlik saklanır, çünkü o okunur ve modül yeniden kurulunca değişmez.
        """
        if not action_id.isdigit():
            return None
        action = self.env['ir.actions.act_window'].sudo().browse(int(action_id)).exists()
        if not action or action.target != 'new' or action.res_model not in self.env or not self.env[action.res_model]._transient:
            return None
        return action.get_external_id().get(action.id) or None

    def _create_buttons(self, buttons, labels):
        """Verilen butonları ({'method': ..., 'domain': ...}) bu düzene ekler ve etiketlerini kurulu tüm dillerde yazar.

        'labels', _form_button_labels çıktısıdır. Formda karşılığı olmayan bir yöntem eklenmez, çünkü
        kullanıcıya gösterilecek bir etiketi yoktur.
        """
        self.ensure_one()
        for button in buttons:
            translations = labels.get(button['method'])
            if not translations:
                continue
            record = self.env['mcp.card.layout.button'].create({
                **button, 'layout_id': self.id,
                'label': translations.get('en_US') or next(iter(translations.values())),
            })
            record.update_field_translations('label', translations)
