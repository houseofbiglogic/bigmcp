# Asistan neler yapabilir?

Siz kendi cümlelerinizle sorarsınız; asistan Odoo'daki doğru modelleri ve alanları kendisi bulur. "Bu
ay İstanbul'daki müşterilere kesilen faturaların toplamı ne?" dediğinizde önce fatura modelini arar,
alanlarını inceler, sonra sorguyu kurar. Her soru için önceden bir hazırlık yapılması gerekmez.

Bağlanan asistan, ilgili kullanıcının yetkileri dahilinde:

- **Okuyabilir:** kayıt arama, listeleme, sayma, gruplama ve toplama (ör. müşteri bazında ciro, ürün
  bazında stok).
- **Gösterebilir:** kayıtları sohbetin içinde, kullanıcının üzerinde doğrudan çalışabildiği tablo,
  kart ve özet ekranlarıyla açma (bkz. [Sohbet içinde kayıtlar](records_in_chat.md)).
- **Yazabilir:** kayıt oluşturma ve güncelleme (yeni müşteri, teklif satırı ekleme, not düşme).
- **İş akışı çalıştırabilir:** teklif onaylama, fatura doğrulama, transfer tamamlama gibi Odoo'daki
  düğmelere karşılık gelen metotları çağırma.
- **Geçmişe bakabilir:** bir kaydın hangi alanını kimin, ne zaman değiştirdiğini söyler (Odoo'nun
  geçmişini tuttuğu alanlar için).
- **Dosya okuyabilir:** Odoo'da kayıtlı belgeler hakkındaki soruları cevaplar (bkz. [Dosya okuma](files.md)).
- **Silebilir:** kullanıcı Odoo'da silebiliyorsa asistan da silebilir.

Arşivlenmiş kayıtlar, siz açıkça istemedikçe aramalara dahil edilmez. Resim ve dosya alanları içerik
yerine boyut olarak döner; böylece büyük dosyalar asistanı yormaz.

## Neler isteyebilirsiniz?

| Amaç | Örnek |
| --- | --- |
| Bulma | "İki haftadan uzun süredir bekleyen teklifler hangileri?" |
| Sayma ve karşılaştırma | "Bu ayın satışlarını geçen ayla, satış temsilcisi bazında karşılaştır." |
| Görme ve çalışma | "Açık görevlerimi göster." |
| Genel bakış | "Bu ayın satışlarını müşteriye göre özetle." |
| Oluşturma | "İzmir'de Ada Ltd. adında bir müşteri oluştur." |
| Değiştirme | "S00042 siparişinin teslim tarihini cuma yap." |
| Toplu değiştirme | "Bu ürünlerin fiyatını %5 artır." |
| İş adımı çalıştırma | "S00042 siparişini onayla." |
| Yapılabilecekleri sorma | "Bu siparişte şu anda ne yapabilirim?" |
| Geçmiş | "Bu siparişin teslim tarihini kim değiştirdi?" |
| Belgeler | "Bu siparişe ekli sözleşmedeki ödeme vadesi ne?" |

## Neler yapamaz?

- Odoo'da sizin yapamadığınız hiçbir şeyi yapamaz: erişim haklarınız her adımda geçerlidir.
- Yöneticinizin [asistanlara kapattığı](settings.md#kapalı-modeller) modellere ulaşamaz.
- Rolünüz [MCP Read-only](roles.md) ise veri değiştiremez.
- Kendiliğinden çalışmaz: yalnızca siz onunla konuşurken iş yapar. Odoo'yu izlemez, size bildirim
  göndermez.
