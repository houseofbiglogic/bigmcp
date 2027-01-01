# A2UI ve MCP Apps

Sohbetteki tablolar, kartlar, formlar ve özetler iki açık standarda dayanır. Bunlar farklı sorunları çözer:

| | Nedir? | BigMCP'deki rolü |
| --- | --- | --- |
| **MCP Apps** | Bir aracın kendi HTML sayfasını getirmesini sağlayan MCP uzantısı; istemci sayfayı sohbetin içinde açar | Kanal: sayfayı açar ve araçlara bağlar |
| **A2UI** | Bir ekranı JSON olarak anlatan biçim: bileşenler, veri ve olaylar | Dil: sunucu neyin çizileceğini söyler, sayfa çizer |

Yalnızca MCP Apps olsaydı her ekranın kendi HTML'i gerekirdi. A2UI ile bütün modeller ve bütün ekranlar için
tek sayfa vardır; ekranları Odoo Python'da kurar ve karta bir alan eklemek JavaScript gerektirmez.

## Sorudan ekrana

1. Asistan `odoo_show`, `odoo_summary` ya da `create_with_form` aracını çağırır.
2. BigMCP iki şey döndürür: asistan için kısa bir metin ve sayfa için A2UI mesajları.
3. İstemci sayfayı okur (`resources/read`) ve korumalı bir iframe içinde açar.
4. Sayfa mesajları çizer.
5. Bir butona tıklanınca istemci üzerinden bir araç çağrılır. BigMCP yeni A2UI mesajlarıyla cevap verir;
   bunlar yalnızca değişen bölümün yerine geçer.
6. Bir değişiklikten sonra sayfa, kullanıcının ne yaptığını asistana bildirir; sohbet oradan devam edebilir.

Sayfa Odoo'ya ya da internete ulaşamaz. Yaptığı her şey istemciden ve
[gömülü ekranın araçlarından](view_tools.md) geçer, aynı kullanıcının yetkileriyle çalışır.

## Asistan ne görür?

A2UI mesajları sonucun `_meta` alanında, `bigmcp/a2ui` anahtarıyla taşınır. İstemciler `_meta`'yı modele
vermez; bu yüzden resimli bir tablo fazladan token harcamaz, asistan yalnızca kısa metni okur.

MCP Apps uzantısını bildirmeyen istemciye ekran verisi hiç gönderilmez, yalnızca metin gider. Claude Code'da
olan budur.

Bazı istemciler `_meta`'yı sayfaya da iletmez. Sayfa bunu fark eder ve aracı aynı argümanlarla kendisi yeniden
çağırır.

## Mesajlar

A2UI **v0.9** kullanılır; üç mesaj türü vardır:

| Mesaj | Ne işe yarar? |
| --- | --- |
| `createSurface` | Ekranı başlatır |
| `updateComponents` | Bileşen ekler ya da aynı kimlikli olanları değiştirir |
| `updateDataModel` | Bileşenlerin bağlı olduğu veriye değer yazar |

Bileşenler ile değerler ayrı tutulur. Kartın alanları `/records/<kart>/<alan>` yoluna bağlıdır, tablodaki satır
da aynı yere bağlıdır; bu yüzden kartta basılan bir buton satırı da günceller.

```json
[
  {"version": "v0.9", "updateComponents": {"surfaceId": "main", "components": [
    {"id": "sale-order-42_title", "component": "Text", "variant": "h4",
     "text": {"path": "/records/sale-order-42/display_name"}}
  ]}},
  {"version": "v0.9", "updateDataModel": {"surfaceId": "main",
    "path": "/records/sale-order-42", "value": {"display_name": "S00042"}}}
]
```

## Bileşenler

Ekranlar A2UI'nin temel kataloğunu kullanır (Card, Column, Row, Text, Image, Button…). Odoo ekranlarının
gerektirdiği ama katalogda bulunmayan bileşenler `a2ui_app/src` içinde eklenmiştir:

| Bileşen | Ne çizer? |
| --- | --- |
| `RecordTable` | Kayıt tablosu: sıralama, sayfalar, seçim, satırın altında açılan kartlar |
| `FieldList` | Kartın etiket ve değerlerini iki hizalı sütunda |
| `LineTable` | Sipariş satırları gibi kayıt satırlarını |
| `LineEditor` | Aynı satırları düzenlerken: değiştirme, ekleme, silme |
| `ChoicePicker` | Kataloğunkinin yerine geçer: açılır liste, seçenek çoksa aranabilen liste |
| `RecordPicker` | Büyük modeller için arama kutusu; kullanıcı yazdıkça kayıt arar |
| `LiveForm` | Odoo penceresinin formu; bir alan değişince yeniden hesaplanır |
| `Stats`, `GroupTable` | Özetin rakamları ve grupları |
| `Link`, `ErrorText` | Kartın başlık satırındaki bağlantılar; kartın içindeki hatalar |

## İçerik nereden gelir?

Ekranda tek tek modellere özgü bir bilgi yoktur. Odoo'yu izler:

- **Kartın alanları ve butonları**, modelin liste görünümünden başlayan [kart düzeninden](card_layouts.md)
  gelir.
- **Satırların sütunları**, modelin form görünümündeki listeden gelir.
- **Neyin düzenlenebileceğine** o kaydın o andaki form görünümü karar verir: `invisible`, `readonly` ve
  `domain` ifadeleri sunucuda hesaplanır.
- **Etiketler, tarihler ve tutarlar** kullanıcının Odoo'daki dilini ve saat dilimini izler.
- **Renkler ve yazı tipleri** istemcinin temasını izler.

Hesaplanamayan koşul sağlanmış sayılır; yani alan gizli ya da kilitli kalır.

## Sayfa ve adresi

Sayfa, bütün script ve stilleri içinde taşıyan tek bir dosyadır: `static/a2ui/index.html`. Adresi modülün
sürümünü içerir:

```text
ui://bigmcp/<modül sürümü>/records.html
```

İstemciler sayfayı adresiyle saklar. Yeni modül sürümünün adresi de yenidir; güncellemeden sonra yeni sayfa bu
sayede yüklenir. Eski sürümlerin adresleri de güncel sayfayla cevap vermeye devam eder.

Başlıca kütüphaneler: `@a2ui/lit` ve `@a2ui/web_core` 0.17, `@modelcontextprotocol/ext-apps` 1.7 ve Lit 3.
Sayfayı değiştirmek için bkz. [Geliştirme](development.md#gömülü-ekranı-değiştirme).
