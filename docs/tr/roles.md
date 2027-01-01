# MCP rolleri

Asistanla bağlanacak her kullanıcıya MCP rolü verilmelidir; rolü olmayan bir kullanıcı geçerli bir
anahtarla bile bağlanamaz.

1. **Ayarlar > Kullanıcılar ve Şirketler > Kullanıcılar**'ı açın.
2. Kullanıcı formunda **MCP Server** başlığı altındaki **MCP Role** alanını seçin:

   | Rol | Yetki |
   | --- | --- |
   | *(boş)* | MCP üzerinden bağlanamaz. |
   | **MCP Read-only** | Bağlanabilir ama yalnızca okur. Veri değiştirebilecek çağrılar, kullanıcı aynı değişikliği Odoo'da yapabilse bile reddedilir; kartlarda işlem butonu görünmez. |
   | **MCP User** | Veri de değiştirebilir. Odoo erişim hakları her çağrıda aynen uygulanır. |
   | **MCP Admin** | MCP User'ın yapabildiklerine ek olarak ayarları, notları, hazır komutları ve kart düzenlerini yönetir, değişiklik kaydını görür. |
3. Kaydedin.

**Ayarlar** uygulamasına tam erişimi olan yöneticiler otomatik olarak **MCP Admin** olur; onlar için
ek bir işlem gerekmez.

::: tip NOT
MCP yetkisi, kullanıcıya yeni bir veri erişimi **vermez**. Kullanıcı Odoo arayüzünde hangi kayıtları
görüp düzenleyebiliyorsa asistan da tam olarak onları görüp düzenleyebilir. Bu yüzden asistana geniş
yetkili bir yönetici hesabı yerine, gerçekten ihtiyaç duyulan yetkilere sahip bir kullanıcı hesabı
bağlamak en güvenli yoldur.
:::
