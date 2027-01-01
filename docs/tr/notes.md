# MCP notları

## Not nedir, neden gerekir?

Asistan Odoo'nun teknik yapısını kendisi keşfeder, ama **sizin** şirketinizin kurallarını bilemez:
"bayi" dediğinizde hangi müşteri etiketini kastettiğinizi, siparişlerin neden iptal edilmemesi
gerektiğini, hangi alanın aslında ne anlama geldiğini. **MCP notu**, bu bilgiyi asistana aktarmanın
yoludur: Odoo'ya yazdığınız kısa bir açıklama, asistan ilgili konuya baktığında otomatik olarak ona
gösterilir.

Notlar, yapay zekâ için yazılmış kısa bir "şirket el kitabı" gibi düşünülebilir. Kod yazmak
gerekmez; düz cümleler yeterlidir.

## Üç kapsam

Bir notun kime, ne zaman gösterileceği **Model** ve **Method** alanlarının doldurulup
doldurulmadığına göre belirlenir:

| Kapsam | Ne zaman gösterilir? |
| --- | --- |
| **Genel** | Model boş. Asistan bağlanır bağlanmaz, her sohbetin başında gösterilir. Şirket geneli kurallar ve terimler için. |
| **Model notu** | Model dolu, metot boş. Asistan o modeli incelediğinde (`describe_model`) gösterilir. Alan anlamları, durum kodları, "şunu yapma" uyarıları için. |
| **Metot notu** | Model ve metot dolu. Asistan o metodu incelediğinde gösterilir; model notunda da "bu metot için not var" diye işaret edilir. Tek bir işlemin kuralları için. |

## Not yazma

Notlar **Ayarlar > Teknik > BigMCP > MCP Notes** menüsündedir (Teknik menüsü için geliştirici
modunun açık olması gerekir). Yalnızca **MCP Admin** rolündeki kullanıcılar yazıp düzenleyebilir.

1. **Yeni**'ye basın.
2. **Başlık**: notun kısa adı. Asistana `- Başlık: içerik` biçiminde gösterilir; başlık da bilgi
   taşır, anlamlı seçin.
3. **Model**: ilgili modeli seçin ya da genel not için boş bırakın.
4. **Metot**: Model seçildiyse görünür. Tek bir metodu hedefliyorsanız teknik adını yazın (ör.
   `action_confirm`, `unlink`).
5. **Sıra**: Aynı kapsamdaki notların gösterim sırası; küçük sayı önce gelir.
6. **İçerik**: asistanın bilmesi gerekenler.
7. Kaydedin. Not, asistanın bir sonraki bağlantısında ya da model incelemesinde devreye girer;
   sunucuyu yeniden başlatmak gerekmez.

Modül, kurulumla birlikte **ORM vocabulary** adlı bir genel not getirir (create = ekle, write =
güncelle, unlink = sil…). Dokunmanız gerekmez; isterseniz düzenleyebilirsiniz.

## Örnekler

**Genel not — şirket terimleri**

- **Başlık:** Company glossary
- **Model:** *(boş)*
- **İçerik:** "Bayi" means a partner tagged with the category "Dealer" (res.partner.category). "Merkez" is the
  company "Biglogic Merkez" (company id 1). Amounts are in TRY unless the record says otherwise;
  prices exclude VAT.

**Genel not — davranış kuralı**

- **Başlık:** Ask before changing data
- **Model:** *(boş)*
- **İçerik:** Before creating, updating or deleting any record, summarise what will change and wait for the
  user's explicit confirmation. Never delete records: archive them instead (write active = false).

**Model notu — satış siparişi**

- **Başlık:** Order states
- **Model:** Sales Order (`sale.order`)
- **İçerik:** state 'draft' and 'sent' are quotations, 'sale' is a confirmed order, 'cancel' is cancelled. "Open
  orders" means state = 'sale' with invoice_status != 'invoiced'. The custom field x_project_code
  holds the customer's project reference and is mandatory for dealers.

**Model notu — müşteri**

- **Başlık:** Customer vs vendor
- **Model:** Contact (`res.partner`)
- **İçerik:** Customers have customer_rank > 0, vendors have supplier_rank > 0. Use company_type = 'company' for
  companies; individual contacts of a company have parent_id set. Phone numbers are stored in
  'phone'; there is no separate mobile field.

**Metot notu — sipariş onaylama**

- **Başlık:** Confirmation rule
- **Model:** Sales Order (`sale.order`)
- **Metot:** `action_confirm`
- **İçerik:** Only confirm an order when the user asks for it explicitly and the order has at least one line.
  Confirmation creates a delivery and cannot be undone from the assistant; tell the user this first.

**Metot notu — silme yasağı**

- **Başlık:** Do not delete invoices
- **Model:** Journal Entry (`account.move`)
- **Metot:** `unlink`
- **İçerik:** Posted invoices must never be deleted; legal numbering would break. Use button_draft +
  button_cancel to cancel, or create a credit note with action_reverse.

## İyi not yazma ipuçları

- **Kısa ve kesin yazın.** Her notun içeriği asistanın belleğinde yer kaplar; gereksiz uzun notlar
  hem maliyet hem dikkat dağıtır.
- **Asistanın diliyle yazın.** Not hangi dilde yazılırsa asistan o dili okur; teknik adları
  (`sale.order`, `action_confirm`) olduğu gibi bırakın.
- **Doğru kapsamı seçin.** Her sohbette gerekmeyen bir bilgiyi genel not yapmayın; ilgili modele ya
  da metoda bağlayın. Genel notlar her bağlantıda gönderilir.
- **Yasakları açıkça yazın.** "Şunu yapma" cümleleri asistanın en iyi uyduğu talimatlardır. Ancak
  bunlar birer ricadır, gerçek engel değildir; kesin yasaklar için Odoo yetkilerini ya da kapalı
  modelleri kullanın (bkz. [Güvenlik](security.md)).
- **Kullanıcıyı gözlemleyin.** Asistan bir soruyu yanlış anladığında ya da yanlış alanı
  kullandığında, o yanlışı düzelten bir not yazın. Notlar bu şekilde zamanla olgunlaşır.
