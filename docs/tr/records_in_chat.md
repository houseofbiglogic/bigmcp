# Sohbet içinde kayıtlar

Claude, Odoo kayıtlarını **sohbetin içinde** açabilir. Ekranı asistan yazmaz; ekran Odoo'nun kendi
verisinden çizilir ve üzerinde yaptığınız her şey kendi Odoo yetkilerinizle çalışır. Ekranlar,
claude.ai ve Claude Desktop gibi MCP Apps destekleyen istemcilerde açılır; Claude Code gibi
diğerleri bunun yerine kısa bir metin özeti alır.

## Tablo ve kartlar

Kayıtları *göstermesini* isteyin: "Açık teklifleri göster". Birden fazla kayıt tablo olarak, tek
kayıt kartıyla açılır; kart tercih ederseniz "kart olarak göster" deyin.

- Bir **satıra** tıklayınca kaydın kartı satırın altında açılır.
- **Sütun başlığına** tıklayınca tablo sıralanır; ikinci tıklama sırayı tersine çevirir.
- Uzun listelerde **Previous** ve **Next** ile sayfalar arasında geçilir.
- Kartın sağ üstündeki **Open in Odoo** bağlantısı kaydı Odoo'da açar.

## Butonlar ve pencereler

Kartlarda, yöneticinin o model için seçtiği işlem butonları bulunur (ör. tekliflerde **Confirm**).
Buton yalnızca o kayıtta geçerliyken görünür; işlemden sonra kart yenilenir.

Ek bilgi isteyen bir buton, Odoo penceresini **kartın içinde** açar: ör. siparişin faturalama
seçenekleri ya da bir fırsatın kaybedilme nedeni. Odoo'da olduğu gibi, bir alanı değiştirince ona
bağlı diğer alanlar da güncellenir. Penceredeki butona basana kadar hiçbir işlem yapılmaz.

İçinde satır ya da dosya bulunan pencereler sohbette gösterilemez; kart bunun yerine Odoo'da devam
etmek için bir bağlantı verir.

## Birden fazla kayıtta tek işlem

Tabloda satırları işaretleyip altta çıkan butona basın, ör. **Confirm (3)**. Sayı, işlemin işaretli
kayıtlardan kaçına uygulanabildiğini gösterir. Bir kaydın hatası diğerlerini durdurmaz; sonuç ve
hatalar tablonun üstünde yazar. Pencere açan butonlar kayıtlarda tek tek çalıştırılır.

## Karttan düzenleme

**Edit**, kartı üzerindeki alanlarla bir forma çevirir. Bunlardan Odoo'nun kendi formunda o anda
görünen ve değiştirilebilenleri değiştirebilirsiniz; onaylı siparişte kilitli olan alan burada da
kilitlidir.

- Kartta görünüyorlarsa sipariş, fatura ve transfer **satırları** değiştirilebilir, eklenebilir ve
  silinebilir (en fazla 50 satırlı kayıtlarda). Yeni satırın fiyatını boş bırakırsanız Odoo
  doldurur. Toplamlar kaydedince güncellenir.
- **Kimsenin değişikliği ezilmez.** Yalnızca sizin değiştirdiğiniz alanlar kaydedilir. Aynı alanı o
  sırada başkası da değiştirdiyse hiçbir şey kaydedilmez ve size bildirilir.

## Yeni kayıt formu

Yeni bir kayıt isteyip bazı bilgileri vermediğinizde ("Ada Ltd. adında müşteri oluştur") asistan,
bildikleri doldurulmuş bir form açabilir. Kayıt ancak siz **Save**'e basınca oluşur. Aynı formu iki
kez kaydetmek ikinci bir kayıt oluşturmaz. Sipariş satırları ve dosyalar bu formda sorulmaz;
satırları asistana sohbette söyleyin.

## Özetler

"Bu ayın satışlarını müşteriye göre özetle" gibi istekler, büyük rakamlar ve gruplardan oluşan bir
özet ekranı açar. Bir rakama ya da gruba tıklayınca arkasındaki kayıtlar görünür. Rakamları asistan
değil, Odoo hesaplar.

## Notlar ve aktiviteler

Karttaki **Notes** bağlantısı kaydın son mesajlarını ve planlanan aktivitelerini gösterir. İç not
ekleyebilir, aktivite planlayabilir ve bir aktiviteyi tamamlandı olarak işaretleyebilirsiniz. İç
notlar müşteriye e-posta ile gitmez.
