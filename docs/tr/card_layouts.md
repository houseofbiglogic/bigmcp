# Kart düzenleri

Kartta nelerin görüneceği **Ayarlar > Teknik > BigMCP > MCP Card Layouts** ekranında belirlenir
(geliştirici modu ve **MCP Admin** rolü gerekir). Sıfırdan başlamanız gerekmez: bir model ilk kez
gösterildiğinde, liste görünümündeki sütunlarla bir düzen kendiliğinden oluşur.

- **Fields (alanlar):** ekleyin, çıkarın, sıralayın. Resimler ve satır alanları (ör. sipariş
  satırları) da eklenebilir. Satış siparişi, satın alma siparişi, fatura ve transferin yeni
  düzenlerinde satırlar hazır gelir; diğer modellerde ve eski düzenlerde elle ekleyin.
- **Buttons (butonlar):** **Add Form Buttons**, modelin Odoo formundaki butonları, pencere açanlar
  dahil, ekler. Gerekmeyenleri silin; butonun hangi kayıtlarda görüneceğini **Visible On** ile
  seçin, boş bırakırsanız her kayıtta görünür. Kartta yalnızca burada listelenen butonlara
  basılabilir.
- **Preview**, kartı gerçek kayıtlarla yeni sekmede gösterir. Butonlar önizlemede çalışmaz.

::: tip NOT
19.0.2.0.19 sürümünden önce oluşmuş düzenlerde pencere açan butonlar yoktur. Bu düzenlerde
**Add Form Buttons**'a bir kez basın.
:::
