# Araç başvurusu

Asistanın gördüğü araçlar. Her biri, [kapalı modeller](settings.md#kapalı-modeller) dışında kullanıcının
erişebildiği bütün modellerde çalışır. Sohbetteki ekranlar ikinci bir araç grubunu kullanır; onlar
[Gömülü ekranın araçları](view_tools.md) sayfasındadır.

| Araç | Amacı | Veri değiştirir |
| --- | --- | :---: |
| [`list_models`](#list_models) | Model bulma | |
| [`describe_model`](#describe_model) | Modelin alanları, metotları, yetkileri ve notları | |
| [`describe_method`](#describe_method) | Metodun parametreleri ve açıklaması | |
| [`search_read`](#search_read) | Kayıt arama ve okuma | |
| [`call_read_method`](#call_read_method) | Sayım, toplam ve okuyan diğer metotlar | |
| [`read_file`](#read_file) | Dosyanın metni | |
| [`record_actions`](#record_actions) | Kayıtta o an yapılabilecek adımlar | |
| [`record_history`](#record_history) | Hangi alanı kim, ne zaman değiştirdi | |
| [`odoo_show`](#odoo_show) | Kayıtları tablo ya da kart olarak gösterme | |
| [`odoo_summary`](#odoo_summary) | Toplamları ve grupları gösterme | |
| [`create_with_form`](#create_with_form) | Yeni kayıt için form açma | |
| [`create_records`](#create_records) | Kayıt oluşturma | ✓ |
| [`update_records`](#update_records) | Kayıt değiştirme | ✓ |
| [`delete_records`](#delete_records) | Kayıt silme | ✓ |
| [`call_method`](#call_method) | İş adımı çalıştırma | ✓ |

İlk on biri `readOnlyHint` ile bildirilir; istemci onları sormadan çalıştırabilir.

**Ortak kurallar**

- Aşağıdaki tablolarda \* zorunlu argümanı gösterir.
- Argümanlar araç çalışmadan önce denetlenir: eksik ve bilinmeyen adlar, türler ve sabit seçenekler.
  Bütün sorunlar tek mesajda bildirilir.
- `null` gönderilen argüman hiç gönderilmemiş sayılır.
- Domain'ler, x2many komutları ve context anahtarları Odoo ORM'indekilerle aynıdır.
- Context'te `{"active_test": false}` yoksa arşivlenmiş kayıtlar gelmez.

## Keşif

### list_models

Kullanıcının okuyabildiği modelleri, tanımlandıkları modüle göre gruplar: `{modül: {model: etiket}}`.
Sınır yoktur, eşleşenlerin hepsi döner.

| Argüman | Açıklama |
| --- | --- |
| `query` | Teknik adın ya da etiketin bir parçası |
| `module` | Yalnızca bu modülün tanımladığı modeller |

Arayüzden oluşturulan modeller `custom` altında listelenir.

### describe_model

| Argüman | Varsayılan | Açıklama |
| --- | --- | --- |
| `model` * | | Teknik ad, ör. `res.partner` |
| `fields` | hepsi | Yalnızca bu alanlar, yardım metinleriyle |
| `include_fields` | `true` | |
| `include_methods` | `true` | |
| `include_orm_methods` | `false` | Her modelde bulunan metotları da listeler |

Döndürdükleri:

- `access`: kullanıcının oluşturma (`create`), değiştirme (`update`) ve silme (`delete`) yetkisi olup
  olmadığı. **MCP Read-only** kullanıcıda üçü de `false`'tur. Kayıt kuralları tek tek kayıtları yine
  kapatabilir.
- `fields`: tür, etiket, zorunluluk, salt okunurluk, ilişki ve seçenekler. `searchable: false`,
  okunabilen ama domain, sıralama ve gruplamada kullanılamayan alanı gösterir.
- `methods`: herkese açık metotlar ve imzaları.
- `notes` ve `method_notes`: modelin [MCP notları](notes.md).

### describe_method

`model` * ve `method` * alır. Parametreleri, docstring'i, metodu tanımlayan modülü ve metot için yazılmış
MCP notlarını döndürür.

## Okuma

### search_read

| Argüman | Varsayılan | Açıklama |
| --- | --- | --- |
| `model` * | | |
| `domain` | `[]` | ör. `[["state", "=", "sale"]]` |
| `fields` | `display_name` | Döndürülecek alanlar |
| `limit` | `80` | |
| `offset` | `0` | |
| `order` | modelin sıralaması | ör. `create_date desc` |
| `context` | | Yalnızca `lang`, `tz`, `active_test`, `bin_size`, `allowed_company_ids` |

`{total, records}` döndürür. `total` eşleşen bütün kayıtları sayar; asistan böylece tam bir cevabı
kesilmiş bir sayfadan ayırabilir. Dosya ve resimler boyut olarak gelir.

### call_read_method

Yalnızca okuyan bir metodu çalıştırır: `search_count`, `formatted_read_group`, `read`, `name_search`,
`default_get`, `fields_get` ve birkaç ORM metodu daha, ayrıca `@api.readonly` ile işaretli her metot.
Diğer metotlar, doğru aracın adı söylenerek reddedilir.

| Argüman | Varsayılan | Açıklama |
| --- | --- | --- |
| `model` *, `method` * | | |
| `ids` | `[]` | Metodun çağrılacağı kayıtlar; model metotlarında boş bırakılır |
| `args`, `kwargs` | | Metodun argümanları |
| `context` | | Ek context anahtarları |

Müşteri ve ay bazında satışlar:

```json
{
  "model": "sale.order",
  "method": "formatted_read_group",
  "kwargs": {
    "domain": [["state", "=", "sale"]],
    "groupby": ["partner_id", "date_order:month"],
    "aggregates": ["amount_total:sum", "__count"]
  }
}
```

### read_file

| Argüman | Varsayılan | Açıklama |
| --- | --- | --- |
| `res_id` * | | Ekin kimliği; `model` verilirse kaydın kimliği |
| `model` | `ir.attachment` | |
| `field` | `raw` | Dosyayı tutan binary alan |
| `offset` | `0` | Başlangıç yeri; önceki parça bunu `next_offset` olarak döndürür |

PDF, `.docx`, `.xlsx`, `.pptx`, OpenDocument, CSV, XML, JSON ve düz metin okur. Metin Odoo'da çıkarılır;
dosyanın kendisi gönderilmez. Bir parça en fazla 50.000 karakterdir.

- Metni olmayan dosya (taranmış belge, resim, `.doc`, `.xls`) hata verir; hiçbir zaman boş metin dönmez.
- PDF'in bazı sayfalarında hiç metin yoksa ya da çok az varsa ilk parça, sayfa numaralarını veren bir
  `warning` taşır.
- UTF-8 olmayan düz metin Windows-1254 (Türkçe) olarak okunur.

### record_actions

`model` * ve `res_id` * alır. Odoo'nun bu kullanıcıya, kaydın formunun başlığında o anda gösterdiği
butonları döndürür; gizli olanlar gelmez.

| Anahtar | Anlamı |
| --- | --- |
| `label` | Butonun üzerindeki yazı |
| `method` | `call_method` ile, `context` verilerek çalıştırılır |
| `window` | Buton, bilgi isteyen bu modelin penceresini açar |
| `context` | Butonun context'i |
| `confirm` | Odoo'nun önce sorduğu soru |

Listeye ya da rapora götüren butonlar alınmaz.

### record_history

| Argüman | Varsayılan | Açıklama |
| --- | --- | --- |
| `model` *, `res_id` * | | |
| `field` | | Yalnızca bu alanın değişiklikleri |
| `limit` | `50` | |

Değişiklikleri en yeniden eskiye döndürür: tarih (UTC), kullanıcı, alan, eski ve yeni değer. Odoo yalnızca
bazı alanların geçmişini tutar; `tracked_fields` onları sayar ve böylece "hiç değişmemiş" ile "geçmişi
tutulmuyor" ayrılabilir. Modelin mesaj geçmişi (chatter) olmalıdır.

## Gösterme

Bunlar [gömülü ekranı](a2ui.md) açar. Asistan da aynı verinin kısa bir metnini alır.

### odoo_show

| Argüman | Varsayılan | Açıklama |
| --- | --- | --- |
| `model` * | | |
| `domain` | `[]` | |
| `limit` | `10` | En fazla 50 |
| `order` | modelin sıralaması | |
| `view` | otomatik | `table` ya da `cards`. Otomatikte birden fazla kayıt tablo, tek kayıt kart olur |

Neyin gösterileceği modelin [kart düzeninden](card_layouts.md) gelir.

### odoo_summary

Bir `title` * ve 1–6 `blocks` * alır. `groupby` olmayan blok büyük rakamlar, olan blok grup başına bir satır
gösterir.

| Blok anahtarı | Varsayılan | Açıklama |
| --- | --- | --- |
| `model` * | | |
| `title` | modelin adı | |
| `domain` | `[]` | |
| `groupby` | | Tek alan; tarihlerde aralıkla, ör. `date_order:month` |
| `measures` | `["__count"]` | `__count` ya da `alan:işlev`; işlevler `sum`, `avg`, `min`, `max`, `count`, `count_distinct` |
| `order` | büyükten küçüğe, tarihler zamana göre | |
| `limit` | `10` | Grup sayısı, en fazla 30 |

```json
{
  "title": "Bu ayın satışları",
  "blocks": [
    {"model": "sale.order", "domain": [["state", "=", "sale"]],
     "measures": ["amount_total:sum", "__count"]},
    {"model": "sale.order", "domain": [["state", "=", "sale"]],
     "groupby": "partner_id", "measures": ["amount_total:sum"], "limit": 5}
  ]
}
```

Rakamları Odoo hesaplar. Farklı para birimlerindeki tutarlar toplanmışsa ekranda bu yazar.

### create_with_form

| Argüman | Açıklama |
| --- | --- |
| `model` * | |
| `values` | Bilinen değerler; kullanıcı yine değiştirebilir |
| `fields` | Sorulmaya değer diğer alanlar |
| `form_id` | Yalnızca ekran kullanır |

Değeri olmayan zorunlu alanlar kendiliğinden eklenir. Formu açmak hiçbir şey oluşturmaz. Satırlar, dosyalar
ve salt okunur alanlar sorulamaz; `values` içinde verilen satırlar kayıtla birlikte kaydedilir.

## Değiştirme

Bu araçların her çağrısı, reddedilenler dahil, [değişiklik kaydına](change_log.md) yazılır.

### create_records

| Argüman | Açıklama |
| --- | --- |
| `model` * | |
| `values` * | Her yeni kayıt için bir nesne taşıyan liste |
| `context` | |

Yeni kayıtların kimliklerini döndürür.

### update_records

`model` *, isteğe bağlı `context` ve değişiklikleri alır. Değişiklikler iki biçimden yalnızca biriyle verilir:

| Biçim | Argümanlar |
| --- | --- |
| Bütün kayıtlara aynı değerler | `ids` ve `values` |
| Her kayda farklı değerler | `records`: `{"id": …, "values": {…}}` listesi |

```json
{
  "model": "product.template",
  "records": [
    {"id": 12, "values": {"list_price": 149.90}},
    {"id": 15, "values": {"list_price": 89.50}}
  ]
}
```

Ya hepsi ya hiçbiri: bir kayıt reddedilirse hiçbiri değişmez ve hata hangi kayıt olduğunu söyler.

### delete_records

`model` * ve `ids` * alır. Silme kalıcıdır. Arşivlenebilen modellerde asistana arşivlemeyi yeğlemesi
söylenir.

`update_records` ve `delete_records` boş listeyi ve var olmayan kimlikleri reddeder. ORM ikisini de sessizce
kabul eder; asistan o zaman yapılmamış bir değişikliği yapıldı diye bildirirdi.

### call_method

[`call_read_method`](#call_read_method) ile aynı argümanları alır. `action_confirm` ya da `action_post` gibi
iş adımlarını ve modelin herkese açık diğer metotlarını çalıştırır.

`create`, `write`, `unlink`, web istemcisinin yazma metotları ve okuma metotları burada, kullanılacak aracın
adı söylenerek reddedilir. Yoksa sipariş onaylamak için verilen sürekli izin silmeyi de kapsardı.

Adı alt çizgiyle başlayan metotlar hiçbir zaman çağrılamaz.
