# -*- coding: utf-8 -*-
import base64

from lxml import etree

from odoo import fields, models
from odoo.exceptions import UserError
from odoo.fields import Domain
from odoo.tools import format_date, format_datetime, formatLang
from odoo.tools.image import image_process
from odoo.tools.mimetypes import guess_mimetype
from odoo.tools.safe_eval import datetime, safe_eval, time
from odoo.tools.view_validation import get_expression_field_names

from .mcp_card_layout import CARD_FIELD_TYPES

# A2UI protokol sürümü: yayınlanmış @a2ui/lit işleyicisinin (0.17) desteklediği v0.9 mesaj biçimi kullanılır.
A2UI_VERSION = "v0.9"
# İşleyicinin temel bileşen kataloğu (Card, Column, Row, Text, Button...); createSurface mesajında bildirilir.
A2UI_CATALOG_ID = "https://a2ui.org/specification/v0_9/catalogs/basic/catalog.json"
# Karta gömülen resimlerin en büyük kenar uzunluğu (piksel): hangi resim alanı seçilirse seçilsin resim buna
# küçültülür, böylece kartların verisi büyük resimlerle şişmez.
CARD_IMAGE_SIZE = 256
# Tek bir ekran (surface) çizilir; kimliği sabittir, çünkü her odoo_show çağrısı kendi iframe'inde açılır.
SURFACE_ID = "main"
# Karttaki satır tablosunun (ör. sipariş satırları) sütun ve satır sınırları: kart sohbetin dar alanına sığmalı, uzun
# siparişler de ekran verisini şişirmemelidir. Kalan satırların sayısı tablonun altında yazar.
MAX_LINE_COLUMNS = 6
MAX_CARD_LINES = 20
# Odoo formunda ürün ile açıklamayı tek hücrede birleştiren sütun bileşenleri. Satırın "name" alanı ürün adını zaten
# içerdiği için, o da görünüyorsa ürün sütunu karta ikinci kez konmaz.
MERGED_PRODUCT_WIDGETS = frozenset({'sol_product_many2one', 'product_label_section_and_note_field'})


class RecordValues:
    """Bir kaydın alan değerlerini, görünüm koşullarının web istemcisinde gördüğü biçimde verir: ilişki alanları yerine kimlikleri.

    Satır listelerinin sütun koşullarındaki "parent" değişkeni de budur (ör. column_invisible="parent.state != 'sale'").
    """
    def __init__(self, record):
        self._record = record

    def __getattr__(self, name):
        value = self._record[name]
        field = self._record._fields[name]
        return value.id if field.type == 'many2one' else value.ids if field.relational else value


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
        artık bulunmayan alanlar düzenden düşülür; böylece kart çizilirken erişim hatası oluşmaz. Satır alanlarında
        ayrıca satır modelinin okunabilir olması ve MCP'ye kapatılmamış olması aranır. 'lines', bu alanların
        sütunlarını taşır: {alan adı: _line_columns çıktısı}. 'form', modelin Odoo formunun, kullanıcının gruplarına
        göre ayıklanmış lxml ağacıdır; satır sütunları ve düzenlenebilen alanlar ondan okunur.
        Etiketler, self'in bağlamındaki dilde okunur.
        """
        layout = self.env['mcp.card.layout'].sudo()._get_or_create(model)
        Model = self.env[model]
        names = [name for name in layout.field_line_ids.mapped('field_id.name')
                 if name in Model._fields and Model._has_field_access(Model._fields[name], 'read')]
        line_names = [name for name in names if Model._fields[name].type == 'one2many']
        blocked = self.env['mcp.server']._blocked_models() if line_names else ()
        refused = {name for name in line_names if Model._fields[name].comodel_name in blocked
                   or not self.env[Model._fields[name].comodel_name].has_access('read')}
        names = [name for name in names if name not in refused]
        form = etree.fromstring(Model.get_view(view_type='form')['arch'])
        return {
            # dict.fromkeys: aynı alan iki satırda seçilmişse kartta bir kez gösterilir.
            'fields': list(dict.fromkeys(names)),
            'buttons': [{'method': button.method, 'label': button.label, 'domain': button._domain()}
                        for button in layout.button_ids],
            'lines': self._line_columns(Model, form, [name for name in line_names if name not in refused]),
            'form': form,
        }

    def _evaluate(self, expression, values):
        """Bir görünümdeki Python ifadesini (koşul, context, domain) verilen değişkenlerle hesaplar.

        Web istemcisinin ifadelere sunduğu genel adlar (uid, context_today, time...) burada da tanımlıdır.
        """
        return safe_eval(expression, {
            'context': dict(self.env.context), 'uid': self.env.uid, 'allowed_company_ids': self.env.companies.ids,
            'current_company_id': self.env.company.id, 'time': time, 'datetime': datetime,
            'context_today': lambda: fields.Date.context_today(self), **values})

    @staticmethod
    def _expression_values(expression, record, parent=None):
        """Bir görünüm ifadesinde adı geçen alanların değerlerini _evaluate için sözlük olarak döndürür.

        Alan olmayan adlar atlanır; ifade onları kullanıyorsa hesaplanırken hata verir. 'parent' verilirse ifade bir
        satır listesinin içindedir ve "parent.state" gibi adlar o kayıttan okunur.
        """
        values = RecordValues(record)
        result = {name: getattr(values, name) for name in get_expression_field_names(expression) if name in record._fields}
        return {**result, 'parent': RecordValues(parent)} if parent is not None else result

    def _node_holds(self, node, attribute, record, parent=None):
        """Düğümün görünüm koşulunun (invisible, readonly, column_invisible) bu kayıtta sağlanıp sağlanmadığını döndürür.

        Koşul yazılmamışsa False döner.
        """
        expression = node.get(attribute)
        return bool(expression) and self._condition_holds(
            expression, lambda: self._expression_values(expression, record, parent))

    def _field_domain(self, field, node, record, parent=None):
        """İlişki alanının Odoo formunda o anda geçerli olan domain'ini düz liste olarak döndürür.

        Görünümdeki domain, yoksa alanın kendi domain'i geçerlidir. Metin olarak yazılmış domain kaydın değerleriyle
        hesaplanır. Hesaplanamıyorsa ya da boş bir listeye dayanıyorsa (ör. ürünü seçilmemiş satırın ölçü birimleri)
        yalnızca alanın sabit domain'i kullanılır: seçenek listesi boş kalmaz, yanlış seçimi Odoo kaydederken reddeder.
        """
        domain = node.get('domain') or field._description_domain(self.env)
        if isinstance(domain, str):
            expression = domain
            try:
                values = self._expression_values(expression, record, parent)
                domain = None if [] in values.values() else self._evaluate(expression, values)
            except Exception:  # noqa: BLE001 - ifade başka modüllerin görünümlerinden gelir, her türlü hata verebilir
                domain = None
        return self._plain_domain(field.get_comodel_domain(self.env[field.model_name]) if domain is None else domain)

    def _plain_domain(self, domain):
        """Domain'i, JSON ile iframe'e gönderilip geri alınabilecek düz listeye çevirir."""
        return [item if isinstance(item, str) else [
            item[0], item[1], self._plain_domain(item[2]) if isinstance(item[2], Domain)
            else list(item[2]) if isinstance(item[2], (tuple, set, frozenset)) else item[2]] for item in domain]

    def _condition_holds(self, expression, values):
        """Bir görünüm koşulunu (invisible, readonly, column_invisible) verilen değişkenlerle hesaplar; sağlanıyorsa True döner.

        Hesaplanamayan koşul (ör. kullanıcının okuyamadığı bir alana bakan) sağlanmış sayılır: alan gizli ya da salt
        okunur kalır. Böylece tek bir koşul kartın tamamını düşürmez, yanlışlıkla bir şey de açmaz.
        """
        try:
            return bool(self._evaluate(expression, values()))
        except Exception:  # noqa: BLE001 - koşullar başka modüllerin görünümlerinden gelir, her türlü hata verebilir
            return True

    def _can_edit(self, record, layout):
        """Kaydın kartından bir şeyin değiştirilip değiştirilemeyeceğini döndürür.

        Kullanıcının yazma hakkı olmalı ve form düzenlemeye kapalı (edit="0") olmamalıdır.
        """
        return not (self.env['mcp.server']._is_readonly_user() or layout['form'].get('edit') in ('0', 'false', 'False')
                    or not record.has_access('write'))

    def _editable_names(self, record, layout):
        """Kaydın kartından değiştirilebilen alanların adlarını döndürür: kaydın adı ve karttaki uygun alanlar.

        Ölçü Odoo'nun kendi formudur: alan orada o anda görünür ve yazılabilir değilse karttan da değiştirilemez
        (ör. onaylı siparişin müşterisi). Formda hiç bulunmayan alan da değiştirilemez. Kaydı yazma hakkı olmayan ve
        salt okunur MCP kullanıcısı için liste boştur. Kart "Edit" bağlantısını bu listeye göre gösterir, kaydederken
        aynı denetim yinelenir (mcp.form._save_edit).
        """
        if not self._can_edit(record, layout):
            return []
        form = layout['form']
        Form = self.env['mcp.form']
        names = dict.fromkeys([record._rec_name or 'display_name', *layout['fields']])
        return [name for name in names if Form._can_ask(record, name) and any(
            self._is_writable_node(node, record) for node in form.xpath("//field[@name=$name][not(ancestor::field)]", name=name))]

    def _is_writable_node(self, node, record):
        """Formdaki bir alanın bu kayıtta görünür ve yazılabilir olup olmadığını döndürür.

        Alanın içinde durduğu sayfa ve grupların gizlenme koşulları da geçerlidir. Tıklanamayan durum çubuğu yazılabilir
        sayılmaz: orada durum yalnızca butonlarla değişir.
        """
        if node.get('widget') == 'statusbar' and 'clickable' not in (node.get('options') or ''):
            return False
        return not (self._node_holds(node, 'readonly', record) or any(
            self._node_holds(parent, 'invisible', record) for parent in (node, *node.iterancestors())))

    def _line_columns(self, Model, form, names):
        """Satır alanlarının kartta gösterilebilecek sütunlarını {alan adı: [sütun]} olarak döndürür.

        Sütunlar, modelin Odoo formundaki ('form') satır listesinden gelir; kartta ayrıca ayarlanmaları gerekmez ve
        gruplara özel sütunlar kendiliğinden ayıklanır. Kullanıcının açmadıkça görmediği sütunlar (optional="hide"),
        sürükleme tutamakları, başlıksız simge sütunları (string="") ve kartta gösterilemeyen türler alınmaz.
        'invisible', sütunun gizlenme koşuludur ve kayda göre değişebildiği için burada değil, _visible_line_columns
        içinde değerlendirilir. Formda satır listesi bulunmayan alanda satırların yalnızca adı gösterilir.
        """
        result = {}
        for name in names:
            Line = self.env[Model._fields[name].comodel_name]
            lists = form.xpath("//field[@name=$name]/list", name=name)
            columns = [{
                'name': node.get('name'),
                'label': node.get('string') or Line._fields[node.get('name')]._description_string(self.env),
                'optional': bool(node.get('optional')),
                'invisible': node.get('column_invisible') or 'False',
                'merges_name': node.get('widget') in MERGED_PRODUCT_WIDGETS,
            } for node in (lists[0].iterchildren('field') if lists else ())
                if node.get('optional') != 'hide' and node.get('widget') != 'handle' and node.get('string') != ''
                and Line._fields[node.get('name')].type in CARD_FIELD_TYPES
                and Line._fields[node.get('name')].type not in ('one2many', 'binary')]
            result[name] = columns or [{
                'name': 'display_name', 'label': Line._fields['display_name']._description_string(self.env),
                'optional': False, 'invisible': 'False', 'merges_name': False}]
        return result

    def _visible_line_columns(self, record, columns):
        """Satır sütunlarından bu kayıtta gösterilecekleri, en fazla MAX_LINE_COLUMNS tanesini döndürür.

        Gizlenme koşulları kaydın değerleriyle hesaplanır: "Delivered" gibi sütunlar yalnızca onaylı siparişte
        görünür. Sütunlar çoksa formda her zaman görünenler (miktar, fiyat, tutar) korunur, kalan yerler isteğe bağlı
        sütunlara sırayla verilir.
        """
        visible = {}
        for column in columns:
            if not self._condition_holds(column['invisible'], lambda: {'parent': RecordValues(record)}):
                visible.setdefault(column['name'], column)
        if 'name' in visible:
            visible = {name: column for name, column in visible.items() if not column['merges_name']}
        free = MAX_LINE_COLUMNS - sum(not column['optional'] for column in visible.values())
        kept = [name for name, column in visible.items() if column['optional']][:max(free, 0)]
        return [column for name, column in visible.items() if not column['optional'] or name in kept][:MAX_LINE_COLUMNS]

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
    @staticmethod
    def _components_message(components):
        """Bileşenleri ekleyen ya da aynı kimlikli olanları değiştiren A2UI mesajı."""
        return {"version": A2UI_VERSION, "updateComponents": {"surfaceId": SURFACE_ID, "components": components}}

    @staticmethod
    def _data_message(path, value):
        """Ekranın veri modelinde verilen yola değer yazan A2UI mesajı."""
        return {"version": A2UI_VERSION, "updateDataModel": {"surfaceId": SURFACE_ID, "path": path, "value": value}}

    def _list_messages(self, records, total, view, page):
        """Bir kayıt listesinin ilk çizimi için gereken A2UI mesajlarını üretir.

        'view' "cards" ise kayıtlar alt alta kartlarla, "table" ise satırına tıklanınca kartı açılan bir tabloyla
        gösterilir (_table_component). Kartların bileşenleri iki görünümde de gönderilir; tabloda satır açılırken
        sunucuya yeniden sorulmaz.

        Sırasıyla ekranı oluşturur (createSurface), başlık ile kayıt kartlarının bileşenlerini
        gönderir (updateComponents) ve kartların bağlandığı verileri yükler (updateDataModel).
        'total', domain ile eşleşen tüm kayıtların sayısıdır; 'page', listeyi üreten aramadır (bkz. _list_parts).
        """
        slot = "records"
        components, values = self._list_parts(records, total, view, page, slot)
        return [
            {"version": A2UI_VERSION, "createSurface": {"surfaceId": SURFACE_ID, "catalogId": A2UI_CATALOG_ID}},
            self._components_message([{"id": "root", "component": "Column", "children": [slot]}, *components]),
            self._data_message("/", {"records": values, "page": {slot: self._page_position(page)}, "notice": {slot: ""}}),
        ]

    def _page_messages(self, records, total, page, slot):
        """Bir tablonun yerine başka bir sayfasını ya da başka bir sıralamasını koyan A2UI mesajlarını üretir.

        'slot', ekranda tablonun durduğu yerin kimliğidir. Özet ekranında birden fazla yer vardır ve başta boştur;
        bir gruba tıklanınca o grubun kayıtları da bu yolla kendi yerine yazılır (mcp.summary). Ekranın geri kalanına
        ve diğer yerlerdeki kayıtların verisine dokunulmaz.
        """
        components, values = self._list_parts(records, total, 'table', page, slot)
        return [
            *(self._data_message(f"/records/{card}", value) for card, value in values.items()),
            self._data_message(f"/page/{slot}", self._page_position(page)),
            self._data_message(f"/notice/{slot}", ""),
            self._components_message(components),
        ]

    @staticmethod
    def _page_position(page):
        """Tablonun iframe'de değiştirilebilen konumu: sıralama ve kaçıncı kayıttan başladığı."""
        return {"order": page['order'], "offset": page['offset']}

    def _list_parts(self, records, total, view, page, slot):
        """Kayıt listesinin (bileşenleri, kart verileri) ikilisini döndürür; en üstteki bileşenin kimliği 'slot' olur.

        'page', listeyi üreten aramadır: {'model', 'domain', 'limit', 'order', 'offset'}. Başlıkta gösterilen ve toplam
        kayıt sayısı, ilk sayfadan sonra da gösterilen aralık yazar.
        """
        layout = self._layout(records._name)
        name = self.env['ir.model']._get(records._name).name
        if page['offset']:
            title = self.env._(
                "%(model)s (%(first)s–%(last)s of %(total)s)", model=name,
                first=page['offset'] + 1, last=page['offset'] + len(records), total=total)
        else:
            title = self.env._("%(model)s (%(shown)s of %(total)s)", model=name, shown=len(records), total=total)
        if records and view == 'table':
            content = self._table_component(records, layout, total, page, slot)
        else:
            content = {"component": "Column", "children": [self._card_id(record) for record in records] or [f"{slot}_empty"]}
        components = [
            {"id": slot, "component": "Column", "children": [f"{slot}_title", f"{slot}_list"]},
            {"id": f"{slot}_title", "component": "Text", "text": title, "variant": "h3"},
            {"id": f"{slot}_list", **content},
        ]
        if not records:
            # Yalnızca kullanıldığında eklenir: köke bağlı olmayan bileşenler katı doğrulamada hata sayılır.
            components.append({"id": f"{slot}_empty", "component": "Text", "text": self.env._("No records found."), "variant": "caption"})
        for record in records:
            components += self._card_components(record, layout)
        return components, {self._card_id(record): self._record_values(record, layout) for record in records}

    def _record_messages(self, record, notice='', url=''):
        """Tek bir kaydın kartını yerinde güncelleyen A2UI mesajlarını üretir.

        Bir buton çalıştırıldıktan sonra kullanılır: kartın bileşenleri yeniden gönderilir (örneğin
        onaylanan siparişte "Confirm" butonu artık listede olmaz) ve kaydın verisi tazelenir.
        Ekranın geri kalanına dokunulmaz. 'notice' kartın altına yazılan açıklamadır (ör. butonun Odoo'da başka bir
        ekran açtığı); 'url' verilirse yanında o ekranı açan bir bağlantı durur. Kart bir sonraki güncellemede
        açıklamasız çizilir.
        """
        layout = self._layout(record._name)
        return [
            {"version": A2UI_VERSION, "updateComponents": {
                "surfaceId": SURFACE_ID, "components": self._card_components(record, layout, notice, url)}},
            {"version": A2UI_VERSION, "updateDataModel": {
                "surfaceId": SURFACE_ID, "path": f"/records/{self._card_id(record)}",
                "value": self._record_values(record, layout)}},
            self._data_message(f"/errors/{self._card_id(record)}", ""),
        ]

    # ------------------------------------------------------------------
    # Kart bileşenleri ve verisi
    # ------------------------------------------------------------------
    @staticmethod
    def _card_id(record):
        """Kaydın kart bileşeninin kimliği (ör. "sale-order-42"); aynı değer veri modelinde kaydın anahtarı olarak da kullanılır.

        Özet ekranında farklı modellerin kayıtları yan yana durabildiği için modelin adını taşır. Aynı kimliği iframe
        uygulaması da hesaplar (cardId, a2ui_app/src/main.js).
        """
        return f"{record._name.replace('.', '-')}-{record.id}"

    def _table_component(self, records, layout, total, page, slot):
        """Kayıtları tablo olarak çizen RecordTable bileşenini döndürür (a2ui_app/src/record_table.js).

        İlk sütun kaydın adıdır, diğerleri kart düzeninin alanlarıdır; resimler ve satır tabloları bir hücreye
        sığmadığı için yalnızca açılan kartta görünür. Hücreler kartlarla aynı veri yollarına bağlıdır, bu yüzden karttaki bir buton kaydı
        değiştirdiğinde satır da güncellenir.

        Başlığına tıklanan sütuna göre sıralama ve sayfa değiştirme, aramayı ('page') taşıyan list_page olayıyla
        yapılır; iframe yalnızca yeni sıralamayı ve başlangıcı /page/<slot> yoluna yazar. 'sort' sütunun sıralanacağı
        alandır, sıralanamayan sütunda boştur. Kart düzeninde butonu olan modellerde satırlar seçilebilir ve butonlar
        seçilen kayıtların hepsinde birden çalıştırılabilir (odoo_bulk_action). Pencere açan butonlar ("bulk" dışında
        kalan, adı noktalı olanlar) her kayıtta ayrı bilgi istediği için toplu çalıştırılmaz. Bir satırda o anda hangi
        butonların geçerli olduğu kaydın verisindeki "_buttons" listesinden okunur.
        """
        model_fields = records._fields
        names = [name for name in layout['fields'] if model_fields[name].type not in ('binary', 'one2many')]
        buttons = [] if self.env['mcp.server']._is_readonly_user() else layout['buttons']
        return {
            "component": "RecordTable",
            "columns": [{
                "label": model_fields[name]._description_string(self.env), "numeric": self._is_numeric(model_fields[name]),
                "sort": name if model_fields[name]._description_sortable(self.env) else "",
            } for name in [records._rec_name or 'display_name', *names]],
            "rows": [{
                "card": self._card_id(record), "cardId": self._card_id(record), "resId": record.id,
                "cells": [{"path": f"/records/{self._card_id(record)}/{name}"} for name in ['display_name', *names]],
                "buttons": {"path": f"/records/{self._card_id(record)}/_buttons"},
            } for record in records],
            "total": total,
            "limit": page['limit'],
            "page": {"path": f"/page/{slot}"},
            "pageAction": {"event": {"name": "list_page", "context": {
                "model": records._name, "domain": self._plain_domain(page['domain']), "limit": page['limit'], "slot": slot,
                "order": {"path": f"/page/{slot}/order"}, "offset": {"path": f"/page/{slot}/offset"}}}},
            "bulk": [{"method": button['method'], "label": button['label']} for button in buttons if '.' not in button['method']],
            "bulkChoice": {"path": f"/bulk/{slot}"},
            "bulkAction": {"event": {"name": "odoo_bulk_action", "context": {
                "model": records._name, "slot": slot,
                "method": {"path": f"/bulk/{slot}/method"}, "res_ids": {"path": f"/bulk/{slot}/res_ids"}}}},
            "notice": {"path": f"/notice/{slot}"},
            "texts": {"select": self.env._("Select"), "selectAll": self.env._("Select all"),
                      "previous": self.env._("Previous"), "next": self.env._("Next")},
        }

    @staticmethod
    def _is_numeric(field):
        """Alanın sütununun sağa yaslanıp yaslanmayacağını döndürür."""
        return field.type in ('integer', 'float', 'monetary')

    def _card_components(self, record, layout, notice='', url=''):
        """Bir kaydın kartını oluşturan bileşenleri düz liste olarak döndürür.

        Kart: başlık (display_name) ile sağında "Edit" bağlantısı (değiştirilebilen alan ya da satır varsa; kartı
        mcp.form forma çevirir), "Notes" bağlantısı (modelin mesajları varsa, mcp.chatter) ve kaydı Odoo'da açan
        bağlantı (_record_url), alanlar, kaydın o anki durumunda geçerli olan butonlar ve varsa açıklama ('notice', 'url'). En
        altta, butonun hatasının yazıldığı yer bulunur (/errors/<kart kimliği>).

        Art arda gelen alanlar, etiketleri ve değerleri aynı hizada duran tek bir FieldList bileşeninde toplanır (a2ui_app/src/record_card.js); araya giren bir resim ya da satır tablosu
        listeyi böler. Satır alanları (one2many) LineTable bileşeniyle çizilir, satırı olmayan kayıtta yer almaz. Resim
        alanları etiketsiz, Image bileşeniyle çizilir; kaydın resmi yoksa bileşen hiç eklenmez (boş adresli bir
        resim kırık görsel olarak görünürdü). Değerler veri modelindeki /records/<kart kimliği>/<alan> yoluna
        bağlanır; böylece bileşenler yeniden gönderilmeden de güncellenebilir.
        Butonun olayı (event) odoo_action aracının adını ve argümanlarını taşır; iframe uygulaması
        tıklamada bu aracı aynen çağırır. Salt okunur MCP kullanıcısına buton gösterilmez, çünkü
        odoo_action onun için her zaman reddedilir (mcp.server._check_write_allowed). Odoo bağlantısını o da
        görür; olayı (open_link) bir araç değildir, iframe uygulaması onu kendisi işler.
        Bileşen kimlikleri alan ve yöntem adlarından değil, düzendeki sıra numaralarından kurulur
        (f0, f1… ve b0, b1…): adlardan kurulan kimlikler "title" ya da "header" gibi sabit kimliklerle
        çakışabilir. Buton numarası düzendeki sıradır, o kayıtta görünenlerin sırası değil; böylece
        bir buton kaybolduğunda diğerlerinin kimliği değişmez.
        """
        card = self._card_id(record)
        path = f"/records/{card}"
        links = []
        components = []
        target = {"model": record._name, "res_id": record.id}
        if self._editable_names(record, layout) or self.env['mcp.line.form']._editable_lines(record, layout):
            links.append(f"{card}_edit")
            components.append({"id": f"{card}_edit", "component": "Link", "label": self.env._("Edit"),
                               "action": {"event": {"name": "edit_record", "context": target}}})
        if self.env['mcp.chatter']._is_available(record):
            links.append(f"{card}_notes_link")
            components.append({"id": f"{card}_notes_link", "component": "Link", "label": self.env._("Notes"),
                               "action": {"event": {"name": "record_notes", "context": target}}})
        links.append(f"{card}_open")
        components += [
            {"id": f"{card}_header", "component": "Row", "align": "center", "children": [f"{card}_title", *links]},
            {"id": f"{card}_title", "component": "Text", "text": {"path": f"{path}/display_name"}, "variant": "h4", "weight": 1},
            {"id": f"{card}_open", "component": "Link", "label": f"{self.env._('Open in Odoo')} ↗",
             "action": {"event": {"name": "open_link", "context": {"url": self._record_url(record)}}}},
        ]
        children = [f"{card}_header"]
        items = None
        for index, name in enumerate(layout['fields']):
            part = f"{card}_f{index}"
            if record._fields[name].type == 'binary':
                if record[name]:
                    components.append({"id": part, "component": "Image", "url": {"path": f"{path}/{name}"},
                                       "fit": "contain", "variant": "smallFeature"})
                    children.append(part)
                    items = None
                continue
            if record._fields[name].type == 'one2many':
                if record[name]:
                    line_fields = record[name]._fields
                    components.append({
                        "id": part, "component": "LineTable", "label": record._fields[name]._description_string(self.env),
                        "columns": [{"label": column['label'], "numeric": self._is_numeric(line_fields[column['name']])}
                                    for column in self._visible_line_columns(record, layout['lines'][name])],
                        "rows": {"path": f"{path}/{name}"}})
                    children.append(part)
                    items = None
                continue
            if items is None:
                items = []
                components.append({"id": part, "component": "FieldList", "items": items})
                children.append(part)
            items.append({"label": record._fields[name]._description_string(self.env), "value": {"path": f"{path}/{name}"}})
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
        if notice:
            parts = [f"{card}_notice_text"]
            components.append({"id": f"{card}_notice_text", "component": "Text", "text": notice, "variant": "caption", "weight": 1})
            if url:
                parts.append(f"{card}_notice_link")
                components.append({"id": f"{card}_notice_link", "component": "Link", "label": f"{self.env._('Continue in Odoo')} ↗",
                                   "action": {"event": {"name": "open_link", "context": {"url": url}}}})
            components.append({"id": f"{card}_notice", "component": "Row", "align": "center", "children": parts})
            children.append(f"{card}_notice")
        components.append({"id": f"{card}_error", "component": "ErrorText", "text": {"path": f"/errors/{card}"}})
        children.append(f"{card}_error")
        return components + [
            {"id": card, "component": "Card", "child": f"{card}_column"},
            {"id": f"{card}_column", "component": "Column", "children": children},
        ]

    def _record_url(self, record):
        """Kaydın Odoo'daki form ekranının tam adresini döndürür (ör. https://odoo.ornek.com/odoo/sale.order/42).

        Sunucu adresi web.base.url parametresinden gelir. Adında nokta bulunmayan modeller web istemcisinin
        beklediği "m-" önekiyle yazılır; önek olmadan istemci adı bir eylem sanırdı.
        """
        model = record._name if '.' in record._name else f"m-{record._name}"
        return f"{self.get_base_url()}/odoo/{model}/{record.id}"

    def _record_values(self, record, layout):
        """Kaydın kartta gösterilen değerlerini, kullanıcıya gösterilecek biçimde döndürür: metinler ve satır tabloları.

        "_buttons", o anda geçerli olan butonların yöntem adlarıdır; tablo seçili satırlara hangi butonların
        uygulanabileceğini ondan anlar.
        """
        values = {name: self._line_rows(record, name, layout['lines'][name]) if name in layout['lines']
                  else self._display_value(record, name) for name in layout['fields']}
        values['display_name'] = record.display_name or ''
        values['_buttons'] = [button['method'] for button in layout['buttons'] if record.filtered_domain(button['domain'])]
        return values

    def _line_rows(self, record, name, columns):
        """Bir satır alanının tablosunu LineTable satırları olarak döndürür; en fazla MAX_CARD_LINES satır.

        Olağan satır {'cells': [metin]} biçimindedir. Ürün taşımayan bölüm başlıkları ve notlar ile tablonun altındaki
        "… more lines" yazısı bütün genişliğe yayılır: {'text': metin, 'bold': başlık mı}.
        """
        columns = self._visible_line_columns(record, columns)
        lines = record[name]
        rows = []
        for line in lines[:MAX_CARD_LINES]:
            kind = line['display_type'] if 'display_type' in line._fields else False
            if kind in ('line_section', 'line_subsection', 'line_note'):
                rows.append({'text': line['name'] or '', 'bold': kind != 'line_note'})
            else:
                rows.append({'cells': [self._display_value(line, column['name']) for column in columns]})
        if len(lines) > MAX_CARD_LINES:
            rows.append({'text': self.env._("… and %s more lines", len(lines) - MAX_CARD_LINES), 'bold': False})
        return rows

    def _summary_values(self, record, layout):
        """Kaydın değerlerini asistana gidecek metin özeti için döndürür: _record_values ile aynı, resimler hariç.

        Gömülü resim verisi asistanın işine yaramaz ve bağlamında çok yer tutar; bu yüzden özete girmez. Satırların
        da aynı nedenle yalnızca sayısı yazılır, asistan gerekirse onları search_read ile okur.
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
        biçimlenir; boş değerler boş metin olur. One2many alanında satır sayısı yazılır. Resim alanları CARD_IMAGE_SIZE'a küçültülüp "data:"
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
        if field.type == 'one2many':
            return str(len(value))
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
