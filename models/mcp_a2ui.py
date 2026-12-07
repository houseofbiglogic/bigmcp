# -*- coding: utf-8 -*-
import json

from odoo import models
from odoo.exceptions import UserError
from odoo.tools import format_date, format_datetime, formatLang, json_default
from odoo.tools.translate import LazyTranslate

_lt = LazyTranslate(__name__)

# A2UI protokol sürümü: yayınlanmış @a2ui/lit işleyicisinin (0.17) desteklediği v0.9 mesaj biçimi kullanılır.
A2UI_VERSION = "v0.9"
# İşleyicinin temel bileşen kataloğu (Card, Column, Row, Text, Button...); createSurface mesajında bildirilir.
A2UI_CATALOG_ID = "https://a2ui.org/specification/v0_9/catalogs/basic/catalog.json"
# A2UI mesajlarını taşıyan gömülü kaynağın MIME türü; iframe uygulaması araç sonucunda bu türü arar.
A2UI_MIME_TYPE = "application/a2ui+json"
# Tek bir ekran (surface) çizilir; kimliği sabittir, çünkü her odoo_show çağrısı kendi iframe'inde açılır.
SURFACE_ID = "main"
# Modele özel kart düzenleri: kartta gösterilecek alanlar ve kayıt üzerinde çalıştırılabilecek butonlar.
# Bir butonun 'domain' değeri, butonun hangi kayıtlarda görüneceğini belirler.
# Burada düzeni olmayan modeller yalnızca görünen adlarıyla (display_name), butonsuz listelenir.
CARD_LAYOUTS = {
    'sale.order': {
        'fields': ['partner_id', 'date_order', 'amount_total', 'state'],
        'buttons': [
            {'method': 'action_confirm', 'label': _lt("Confirm"), 'domain': [('state', 'in', ('draft', 'sent'))]},
        ],
    },
}
EMPTY_LAYOUT = {'fields': [], 'buttons': []}


class McpA2ui(models.AbstractModel):
    """Odoo kayıtlarını A2UI mesajlarına çeviren dönüştürücü.

    Üretim tamamen deterministiktir: mesajlar kayıtların alan değerlerinden ve CARD_LAYOUTS
    içindeki kart düzeninden şablonla kurulur, herhangi bir dil modeli kullanılmaz.
    mcp.server modelindeki odoo_show ve odoo_action araçları tarafından çağrılır; üretilen
    mesajları Claude'un içindeki iframe uygulaması (static/a2ui/index.html) çizer.
    """
    _name = 'mcp.a2ui'
    _description = 'MCP A2UI Builder'

    def _layout(self, model):
        """Modelin kart düzenini döndürür; tanımlı düzen yoksa alansız ve butonsuz boş düzeni verir."""
        return CARD_LAYOUTS.get(model, EMPTY_LAYOUT)

    def _check_button(self, model, method):
        """Yöntemin, modelin kart düzeninde buton olarak tanımlı olduğunu doğrular.

        odoo_action aracı yalnızca ekranda gerçekten sunulan butonları çalıştırabilsin diye vardır;
        tanımlı olmayan bir yöntem istenirse UserError fırlatır.
        """
        if method not in [button['method'] for button in self._layout(model)['buttons']]:
            raise UserError(self.env._("Method %(method)s is not an available action for model %(model)s.",
                                       method=method, model=model))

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

    def _resource(self, messages):
        """A2UI mesajlarını, MCP araç sonucuna konacak gömülü kaynak (embedded resource) bloğuna sarar."""
        return {"type": "resource", "resource": {
            "uri": f"a2ui://{SURFACE_ID}",
            "mimeType": A2UI_MIME_TYPE,
            "text": json.dumps(messages, default=json_default, ensure_ascii=False, separators=(',', ':')),
        }}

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
        geçerli olan butonlar. Metinler veri modelindeki /records/<kart kimliği>/<alan> yoluna bağlanır;
        böylece değerler bileşenler yeniden gönderilmeden de güncellenebilir.
        Butonun olayı (event) odoo_action aracının adını ve argümanlarını taşır; iframe uygulaması
        tıklamada bu aracı aynen çağırır.
        """
        card = self._card_id(record)
        path = f"/records/{card}"
        components = [{"id": f"{card}_title", "component": "Text", "text": {"path": f"{path}/display_name"}, "variant": "h4"}]
        children = [f"{card}_title"]
        for name in layout['fields']:
            components += [
                {"id": f"{card}_{name}", "component": "Row", "children": [f"{card}_{name}_label", f"{card}_{name}_value"]},
                {"id": f"{card}_{name}_label", "component": "Text",
                 "text": record._fields[name]._description_string(self.env), "variant": "caption"},
                {"id": f"{card}_{name}_value", "component": "Text", "text": {"path": f"{path}/{name}"}},
            ]
            children.append(f"{card}_{name}")
        buttons = [button for button in layout['buttons'] if record.filtered_domain(button['domain'])]
        for button in buttons:
            button_id = f"{card}_{button['method']}"
            components += [
                {"id": button_id, "component": "Button", "child": f"{button_id}_label", "variant": "primary",
                 "action": {"event": {"name": "odoo_action", "context": {
                     "model": record._name, "res_id": record.id, "method": button['method']}}}},
                # str(): LazyTranslate etiketi, kullanıcının dilindeki düz metne burada çevrilir.
                {"id": f"{button_id}_label", "component": "Text", "text": str(button['label'])},
            ]
        if buttons:
            components.append({"id": f"{card}_buttons", "component": "Row",
                               "children": [f"{card}_{button['method']}" for button in buttons]})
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

    def _display_value(self, record, name):
        """Bir alan değerini Odoo arayüzünde göründüğü gibi metne çevirir.

        Many2one görünen adıyla, selection etiketiyle, monetary para birimiyle, tarih ve tarih-saat
        alanları kullanıcının dil ve saat dilimi ayarlarıyla biçimlenir; boş değerler boş metin olur.
        """
        field = record._fields[name]
        value = record[name]
        if field.type == 'many2one':
            return value.display_name or ''
        if field.type == 'selection':
            return dict(field._description_selection(self.env)).get(value, '')
        if field.type == 'monetary':
            return formatLang(self.env, value, currency_obj=record[field.get_currency_field(record)])
        if field.type == 'datetime':
            return format_datetime(self.env, value) if value else ''
        if field.type == 'date':
            return format_date(self.env, value) if value else ''
        return '' if value is False or value is None else str(value)
