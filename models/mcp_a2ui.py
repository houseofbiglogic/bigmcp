# -*- coding: utf-8 -*-
import base64

from odoo import models
from odoo.exceptions import UserError
from odoo.tools import format_date, format_datetime, formatLang
from odoo.tools.image import image_process
from odoo.tools.mimetypes import guess_mimetype

# A2UI protokol sürümü: yayınlanmış @a2ui/lit işleyicisinin (0.17) desteklediği v0.9 mesaj biçimi kullanılır.
A2UI_VERSION = "v0.9"
# İşleyicinin temel bileşen kataloğu (Card, Column, Row, Text, Button...); createSurface mesajında bildirilir.
A2UI_CATALOG_ID = "https://a2ui.org/specification/v0_9/catalogs/basic/catalog.json"
# Karta gömülen resimlerin en büyük kenar uzunluğu (piksel): hangi resim alanı seçilirse seçilsin resim buna
# küçültülür, böylece kartların verisi büyük resimlerle şişmez.
CARD_IMAGE_SIZE = 256
# Tek bir ekran (surface) çizilir; kimliği sabittir, çünkü her odoo_show çağrısı kendi iframe'inde açılır.
SURFACE_ID = "main"


class McpA2ui(models.AbstractModel):
    """Odoo kayıtlarını A2UI mesajlarına çeviren dönüştürücü.

    Üretim tamamen deterministiktir: mesajlar kayıtların alan değerlerinden ve modelin kart
    düzeninden (mcp.card.layout) şablonla kurulur, herhangi bir dil modeli kullanılmaz.
    mcp.server modelindeki odoo_show ve odoo_action araçları tarafından çağrılır; üretilen
    mesajları Claude'un içindeki iframe uygulaması (static/a2ui/index.html) çizer.
    """
    _name = 'mcp.a2ui'
    _description = 'MCP A2UI Builder'

    def _layout(self, model):
        """Modelin kart düzenini {'fields': [alan adları], 'buttons': [{'method', 'label', 'domain'}]} olarak döndürür.

        Düzen mcp.card.layout kaydından okunur; model için kayıt yoksa otomatik düzen o anda oluşturulur.
        Kayıt sudo ile okunur ve oluşturulur, çünkü düzen bir yapılandırmadır ve bağlanan kullanıcının
        ona erişim hakkı olması beklenmez. Kullanıcının okuyamadığı alanlar (alan grupları) ve modelde
        artık bulunmayan alanlar düzenden düşülür; böylece kart çizilirken erişim hatası oluşmaz.
        Etiketler, self'in bağlamındaki dilde okunur.
        """
        layout = self.env['mcp.card.layout'].sudo()._get_or_create(model)
        Model = self.env[model]
        names = [name for name in layout.field_line_ids.mapped('field_id.name')
                 if name in Model._fields and Model._has_field_access(Model._fields[name], 'read')]
        return {
            # dict.fromkeys: aynı alan iki satırda seçilmişse kartta bir kez gösterilir.
            'fields': list(dict.fromkeys(names)),
            'buttons': [{'method': button.method, 'label': button.label, 'domain': button._domain()}
                        for button in layout.button_ids],
        }

    def _check_button(self, record, method):
        """Yöntemin, kaydın kartında o anda gerçekten sunulan bir buton olduğunu doğrular.

        odoo_action aracı yalnızca ekranda görünen butonları çalıştırabilsin diye vardır: yöntem modelin
        kart düzeninde tanımlı olmalı ve butonun görünme koşulu bu kayıt için sağlanmalıdır.
        Aksi halde UserError fırlatır.
        """
        buttons = [button for button in self._layout(record._name)['buttons'] if button['method'] == method]
        if not any(record.filtered_domain(button['domain']) for button in buttons):
            raise UserError(self.env._("Method %(method)s is not an available action for this record of model %(model)s.",
                                       method=method, model=record._name))

    # ------------------------------------------------------------------
    # Mesaj üretimi
    # ------------------------------------------------------------------
    def _list_messages(self, records, total):
        """Bir kayıt listesinin ilk çizimi için gereken A2UI mesajlarını üretir.

        Sırasıyla ekranı oluşturur (createSurface), başlık ile kayıt kartlarının bileşenlerini
        gönderir (updateComponents) ve kartların bağlandığı verileri yükler (updateDataModel).
        'total', domain ile eşleşen tüm kayıtların sayısıdır; başlıkta "gösterilen / toplam" olarak yazılır.
        """
        layout = self._layout(records._name)
        title = self.env._(
            "%(model)s (%(shown)s of %(total)s)",
            model=self.env['ir.model']._get(records._name).name, shown=len(records), total=total)
        components = [
            {"id": "root", "component": "Column", "children": ["title", "list"]},
            {"id": "title", "component": "Text", "text": title, "variant": "h3"},
            {"id": "list", "component": "Column",
             "children": [self._card_id(record) for record in records] or ["empty"]},
        ]
        if not records:
            # Yalnızca kullanıldığında eklenir: köke bağlı olmayan bileşenler katı doğrulamada hata sayılır.
            components.append(
                {"id": "empty", "component": "Text", "text": self.env._("No records found."), "variant": "caption"})
        for record in records:
            components += self._card_components(record, layout)
        data = {"records": {self._card_id(record): self._record_values(record, layout) for record in records}}
        return [
            {"version": A2UI_VERSION, "createSurface": {"surfaceId": SURFACE_ID, "catalogId": A2UI_CATALOG_ID}},
            {"version": A2UI_VERSION, "updateComponents": {"surfaceId": SURFACE_ID, "components": components}},
            {"version": A2UI_VERSION, "updateDataModel": {"surfaceId": SURFACE_ID, "path": "/", "value": data}},
        ]

    def _record_messages(self, record):
        """Tek bir kaydın kartını yerinde güncelleyen A2UI mesajlarını üretir.

        Bir buton çalıştırıldıktan sonra kullanılır: kartın bileşenleri yeniden gönderilir (örneğin
        onaylanan siparişte "Confirm" butonu artık listede olmaz) ve kaydın verisi tazelenir.
        Ekranın geri kalanına dokunulmaz.
        """
        layout = self._layout(record._name)
        return [
            {"version": A2UI_VERSION, "updateComponents": {
                "surfaceId": SURFACE_ID, "components": self._card_components(record, layout)}},
            {"version": A2UI_VERSION, "updateDataModel": {
                "surfaceId": SURFACE_ID, "path": f"/records/{self._card_id(record)}",
                "value": self._record_values(record, layout)}},
        ]

    # ------------------------------------------------------------------
    # Kart bileşenleri ve verisi
    # ------------------------------------------------------------------
    @staticmethod
    def _card_id(record):
        """Kaydın kart bileşeninin kimliği; aynı değer veri modelinde kaydın anahtarı olarak da kullanılır."""
        return f"r{record.id}"

    def _card_components(self, record, layout):
        """Bir kaydın kartını oluşturan bileşenleri düz liste olarak döndürür.

        Kart: başlık (display_name), her alan için "etiket + değer" satırı ve kaydın o anki durumunda
        geçerli olan butonlar. Resim alanları etiketsiz, Image bileşeniyle çizilir; kaydın resmi yoksa
        bileşen hiç eklenmez (boş adresli bir resim kırık görsel olarak görünürdü). Metinler veri modelindeki /records/<kart kimliği>/<alan> yoluna bağlanır;
        böylece değerler bileşenler yeniden gönderilmeden de güncellenebilir.
        Butonun olayı (event) odoo_action aracının adını ve argümanlarını taşır; iframe uygulaması
        tıklamada bu aracı aynen çağırır. Salt okunur MCP kullanıcısına buton gösterilmez, çünkü
        odoo_action onun için her zaman reddedilir (mcp.server._check_write_allowed).
        Bileşen kimlikleri alan ve yöntem adlarından değil, düzendeki sıra numaralarından kurulur
        (f0, f1… ve b0, b1…): adlardan kurulan kimlikler çakışabilir (örneğin "x" alanının etiketi ile
        "x_label" alanı). Buton numarası düzendeki sıradır, o kayıtta görünenlerin sırası değil; böylece
        bir buton kaybolduğunda diğerlerinin kimliği değişmez.
        """
        card = self._card_id(record)
        path = f"/records/{card}"
        components = [{"id": f"{card}_title", "component": "Text", "text": {"path": f"{path}/display_name"}, "variant": "h4"}]
        children = [f"{card}_title"]
        for index, name in enumerate(layout['fields']):
            row = f"{card}_f{index}"
            if record._fields[name].type == 'binary':
                if record[name]:
                    components.append({"id": row, "component": "Image", "url": {"path": f"{path}/{name}"},
                                       "fit": "contain", "variant": "smallFeature"})
                    children.append(row)
                continue
            components += [
                {"id": row, "component": "Row", "children": [f"{row}_label", f"{row}_value"]},
                {"id": f"{row}_label", "component": "Text",
                 "text": record._fields[name]._description_string(self.env), "variant": "caption"},
                {"id": f"{row}_value", "component": "Text", "text": {"path": f"{path}/{name}"}},
            ]
            children.append(row)
        button_ids = []
        buttons = [] if self.env['mcp.server']._is_readonly_user() else layout['buttons']
        for index, button in enumerate(buttons):
            if not record.filtered_domain(button['domain']):
                continue
            button_id = f"{card}_b{index}"
            components += [
                {"id": button_id, "component": "Button", "child": f"{button_id}_label", "variant": "primary",
                 "action": {"event": {"name": "odoo_action", "context": {
                     "model": record._name, "res_id": record.id, "method": button['method']}}}},
                {"id": f"{button_id}_label", "component": "Text", "text": button['label']},
            ]
            button_ids.append(button_id)
        if button_ids:
            components.append({"id": f"{card}_buttons", "component": "Row", "children": button_ids})
            children.append(f"{card}_buttons")
        return components + [
            {"id": card, "component": "Card", "child": f"{card}_column"},
            {"id": f"{card}_column", "component": "Column", "children": children},
        ]

    def _record_values(self, record, layout):
        """Kaydın kartta gösterilen değerlerini, kullanıcıya gösterilecek biçimde metin olarak döndürür."""
        values = {name: self._display_value(record, name) for name in layout['fields']}
        values['display_name'] = record.display_name or ''
        return values

    def _summary_values(self, record, layout):
        """Kaydın değerlerini asistana gidecek metin özeti için döndürür: _record_values ile aynı, resimler hariç.

        Gömülü resim verisi asistanın işine yaramaz ve bağlamında çok yer tutar; bu yüzden özete girmez.
        """
        values = {name: self._display_value(record, name) for name in layout['fields']
                  if record._fields[name].type != 'binary'}
        values['display_name'] = record.display_name or ''
        return values

    def _display_value(self, record, name):
        """Bir alan değerini Odoo arayüzünde göründüğü gibi metne çevirir.

        Many2one görünen adıyla, many2many görünen adların virgüllü listesiyle, selection etiketiyle,
        monetary para birimiyle, ondalıklı sayılar alanın basamak sayısıyla, evet/hayır alanları
        "Yes"/"No" ile, tarih ve tarih-saat alanları kullanıcının dil ve saat dilimi ayarlarıyla
        biçimlenir; boş değerler boş metin olur. Resim alanları CARD_IMAGE_SIZE'a küçültülüp "data:"
        adresi olarak döndürülür: iframe Odoo'ya bağlanamadığı için resim verinin içinde taşınır.
        """
        field = record._fields[name]
        value = record[name]
        if field.type == 'binary':
            if not value:
                return ''
            image = image_process(base64.b64decode(value), size=(CARD_IMAGE_SIZE, CARD_IMAGE_SIZE))
            return f"data:{guess_mimetype(image)};base64,{base64.b64encode(image).decode()}"
        if field.type == 'many2one':
            return value.display_name or ''
        if field.type == 'many2many':
            return ", ".join(value.mapped('display_name'))
        if field.type == 'boolean':
            return self.env._("Yes") if value else self.env._("No")
        if field.type == 'float':
            digits = field.get_digits(self.env)
            return formatLang(self.env, value, digits=digits[1] if digits else 2)
        if field.type == 'selection':
            return dict(field._description_selection(self.env)).get(value, '')
        if field.type == 'monetary':
            return formatLang(self.env, value, currency_obj=record[field.get_currency_field(record)])
        if field.type == 'datetime':
            return format_datetime(self.env, value) if value else ''
        if field.type == 'date':
            return format_date(self.env, value) if value else ''
        return '' if value is False or value is None else str(value)
