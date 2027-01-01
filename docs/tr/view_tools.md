# Gömülü ekranın araçları

Sohbetteki ekranlar, kullanıcı tıkladığında bu araçları çağırır. Araçlar `app` görünürlüğüyle bildirilir;
bu, istemciden onları asistana göstermemesini ister. Her biri, ekranın değişen bölümü için A2UI mesajlarıyla
cevap verir.

::: tip NOT
Görünürlük istemciden bir ricadır, engel değildir. Bu yüzden bu araçlar her şeyi, herkes çağırabilirmiş gibi
sunucuda denetler.
:::

| Araç | Kullanıcı ne yapınca çağrılır? | Veri değiştirir |
| --- | --- | :---: |
| `list_page` | tabloyu sıralayınca, sayfa çevirince ya da özetteki bir rakamı açınca | |
| `search_choices` | formdaki arama kutusuna yazınca | |
| `odoo_action` | karttaki bir butona basınca | ✓ |
| `odoo_bulk_action` | satırları işaretleyip tablonun altındaki butona basınca | ✓ |
| `wizard_change` | Odoo penceresinde bir alanı değiştirince; hiçbir şey kaydedilmez | |
| `run_wizard` | Odoo penceresinin butonuna basınca | ✓ |
| `submit_form` | yeni kayıt formunu kaydedince | ✓ |
| `edit_record` | **Edit**'e basınca | |
| `save_record` | düzenlenen kartı kaydedince | ✓ |
| `record_notes` | **Notes**'u açınca | |
| `add_note` | iç not ekleyince | ✓ |
| `schedule_activity` | aktivite planlayınca | ✓ |
| `complete_activity` | aktiviteyi tamamlandı olarak işaretleyince | ✓ |

Veri değiştirebilecek çağrılar **MCP Read-only** kullanıcılar için reddedilir ve
[değişiklik kaydına](change_log.md) yazılır.

## Butonlar

`odoo_action` yalnızca kartın sunduğunu çalıştırır: metot [kart düzeninde](card_layouts.md) bulunmalı ve
**Visible On** koşulu o anda kaydı kapsamalıdır.

Sonrasını Odoo'nun döndürdüğü şey belirler:

| Butonun döndürdüğü | Kartta görünen |
| --- | --- |
| hiçbir şey | kartın yeni hali |
| bir mesaj | kartın yeni hali ve mesaj |
| bilgi isteyen bir pencere | kartın içinde pencere |
| başka bir kayıt, bir sayfa ya da çizilemeyen bir ekran | Odoo'da devam etmek için bağlantı |

`odoo_bulk_action` her kaydı kendi savepoint'inde işler: bir hata diğerlerini geri almaz. En fazla 50 kayıt alır.
Pencere açan buton toplu çalıştırılamaz.

## Odoo pencereleri

Pencere (Odoo'da geçici model) kendi form görünümünden çizilir. Kullanıcı bir alanı değiştirince sunucu, Odoo'nun
web istemcisiyle aynı `onchange`'i çalıştırır ve pencereyi yeniden gönderir.

- **Pencere açıkken hiçbir şey saklanmaz.** Hangi pencerenin hangi kayda ait olduğu imzalı bir metinde (token)
  taşınır. Token 24 saat ve yalnızca pencereyi açan kullanıcı için geçerlidir.
- **Bir pencere bir kez çalışır.** Butonuna ikinci kez basmak ikinci bir fatura ya da ödeme değil, hata üretir.
- Doldurulması gereken satır ya da dosya bulunan pencere çizilemez. Kart o zaman Odoo'ya bağlantı verir.

## Kartı kaydetme

`save_record`, değerlerin hem şimdiki hem de form açıldığındaki halini alır ve kayıtla karşılaştırır:

1. Yalnızca kullanıcının değiştirdiği alanlar yazılır.
2. Aynı alanı o sırada başkası da değiştirdiyse hiçbir şey kaydedilmez ve kullanıcıya bildirilir.
3. Sunucu, her alanın o kayıtta değiştirilip değiştirilemeyeceğini yeniden denetler.

## İki kez kaydetme

Bir sohbet ertesi gün, içindeki formla birlikte yeniden açılabilir. Bu yüzden her formun bir kimliği vardır ve
kaydedilen formların kimlikleri `mcp.form` modelinde tutulur. Yeni kayıt formunu tekrar kaydetmek, daha önce
oluşmuş kaydı gösterir. Satır ekleyen düzenlemeler de aynı biçimde korunur.
