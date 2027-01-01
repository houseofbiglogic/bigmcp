# Güvenlik

- **Her çağrı, anahtarın sahibi kullanıcı olarak çalışır.** Erişim hakları ve kayıt kuralları Odoo
  arayüzündeki gibi uygulanır. Asistana verilen hesap ne kadar yetkiliyse asistan o kadar şey
  yapabilir; en az yetkili uygun hesabı tercih edin.
- **MCP rolü şarttır.** Rolü olmayan kullanıcı, geçerli anahtarla bile reddedilir. Bir kullanıcının
  asistan erişimini kesmek için rolü boşaltmak yeterlidir; anahtarını silmeye gerek yoktur.
- **Yalnızca bilgi alacaklara MCP Read-only verin.** Bu rol sadece MCP araçlarını sınırlar; aynı API
  anahtarı XML-RPC gibi başka bir yoldan kullanılırsa kullanıcının Odoo yetkileri geçerlidir.
- **Hassas modelleri kapatın.** Hiçbir asistanın görmemesi gerekenleri **MCP Blocked Models**
  listesine ekleyin (bkz. [Kapalı modeller](settings.md#kapalı-modeller)).
- **Ortak anahtara dikkat edin.** Claude'un Team ve Enterprise planlarında bütün kurum tek bir
  bağlayıcının anahtarını kullanır (bkz. [Asistanı bağlama](connect.md)).
- **Anahtarlara süre verin.** Süresi dolan anahtar kendiliğinden kapanır. Çalışan ayrılınca ya da
  cihaz kaybolunca anahtarı profil ekranından silin.
- **HTTPS kullanın.** Anahtar her istekte başlık olarak gider.
- **MCP notları bir engel değildir.** Asistan nota uymayabilir; gerçek kısıtlamaları Odoo
  yetkileriyle kurun.
- **Değişiklikler izlenebilir.** Veri değiştirebilecek çağrılar değişiklik kaydında tutulur (bkz. [Değişiklik kaydı](change_log.md)); her araç çağrısı ayrıca kullanıcı, araç ve parametreleriyle Odoo sunucu günlüğüne yazılır.
  Gizli değerler ikisinde de maskelenir.
