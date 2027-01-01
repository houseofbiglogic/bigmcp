# Claude'daki izinler

Claude bir aracı çalıştırmadan önce onayınızı ister ve isterseniz o araca sürekli izin vermenizi
sağlar. Oluşturma, güncelleme, silme ve iş adımları ayrı araçlar olduğu için birine verdiğiniz
sürekli izin diğerini kapsamaz: sipariş onaylamak için `call_method` aracına sürekli izin veren
kullanıcıya, bir kayıt silinmeden önce yine sorulur.

- Okuma araçlarına ([araç başvurusunda](tools.md) listelenir) güvenle sürekli izin verebilirsiniz.
- `delete_records` için onayı açık bırakın.

Bu izinler kolaylık içindir, gerçek engel değildir; asıl güvence kullanıcının Odoo yetkileridir
(bkz. [Güvenlik](security.md)).
