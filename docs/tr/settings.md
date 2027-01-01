# Ayarlar

**Ayarlar > BigMCP** sayfasında üç ayar bulunur (sol menüde modülün ikonuyla listelenir; yalnızca
**MCP Admin** rolündekiler görür):

- **MCP Cache Duration (minutes)** — istemcinin araç listesini, genel notları ve hazır komutları
  yeniden sormadan ne kadar süre kullanabileceği (bkz. [Önbellek süresi](#önbellek-süresi)).
- **MCP Allowed Origins** — tarayıcıdan gelen bağlantılara hangi sitelerin izinli olduğu (bkz. [İzinli kaynaklar](#izinli-kaynaklar)).
- **MCP Blocked Models** — hangi modellerin asistanlara tamamen kapalı olduğu (bkz. [Kapalı modeller](#kapalı-modeller)).

## Önbellek süresi

Asistan istemcisi her sohbette, bazen her mesajda "hangi araçlar var, sunucu talimatları ne?" diye
sorar. Bu cevaplar nadiren değişir; o yüzden BigMCP istemciye "bu cevabı şu kadar dakika sakla,
yeniden sorma" der. Varsayılan **10 dakika**.

Süre; araç listesini (yalnızca modülün yeni sürümüyle değişir), **genel MCP notlarını** ve
**hazır komutları** etkiler. Yani yeni yazdığınız bir genel not ya da komut, asistana en geç bu süre
kadar gecikmeyle ulaşır. Model ve metot notları bundan etkilenmez; onlar her incelemede taze gider.

- Notları sık düzenliyor ve hemen etkisini görmek istiyorsanız süreyi kısaltın (ör. 1).
- Not değişikliği nadirse ve istemci trafiğini azaltmak istiyorsanız uzatın (ör. 60).
- Boş bırakmak ya da `0` yazmak varsayılan 10 dakikaya döndürür; önbelleği tamamen kapatmanın yolu
  yoktur, 1 dakika en kısa pratik değerdir.

Bu süre yalnızca 2026-07-28 ve sonrası istemcilerde kullanılır; eski istemciler bu bilgiyi almaz ve
her seferinde sorar.

## İzinli kaynaklar

Bir web sayfası, kullanıcının tarayıcısı üzerinden `/mcp` adresine istek gönderebilir; tarayıcı bu
isteğe sayfanın adresini (**Origin**) ekler. MCP güvenlik kuralı, sunucunun bu adresi kontrol edip
tanımadığı sitelerden gelen istekleri reddetmesini (`403`) öngörür; böylece kötü niyetli bir site,
tarayıcınızdaki oturumu kullanarak Odoo'nuza erişemez. BigMCP bu kontrolü
**varsayılan olarak kapalı** tutar ve kararı size bırakır:

- **Yıldız (``*``, varsayılan):** her site kabul edilir; kontrol fiilen kapalıdır. Alanı boş
  bırakmak da bu anlama gelir.
- **Adres listesi:** virgülle ayrılmış siteler, ör. `https://claude.ai, https://app.sirketiniz.com`.
  Yalnızca listedekiler ve Odoo'nun kendi adresi kabul edilir. Tarayıcı erişimini tamamen Odoo'nun
  kendi adresine kısıtlamak için listeye yalnızca o adresi yazın.

Claude Desktop, Claude Code ve sunucudan sunucuya bağlanan bağlayıcılar Origin başlığı göndermez;
onlar bu ayardan hiçbir durumda etkilenmez. Kontrolü açmak istiyorsanız (adres listesi girerseniz)
kullandığınız tarayıcı tabanlı MCP istemcilerinin adreslerini listeye eklemeyi unutmayın; aksi halde
`403` alırlar.

## Kapalı modeller

Asistanlar bu listedeki modellere, kullanıcının Odoo yetkisi ne olursa olsun, hiç erişemez: modeller
model listesinde görünmez ve bütün araçlar onları reddeder. Kural MCP Admin rolündekiler ve Odoo
içindeki yapay zekâ asistanı (`bigai` modülü) için de geçerlidir.

Modül güvenli bir başlangıç listesiyle gelir: sistem parametreleri, API anahtarları, zamanlanmış
işler, kayıt kuralları, erişim hakları, sunucu eylemleri, modüller, giden posta sunucuları ve
kullanıcı tanımlı varsayılanlar. Asistanların hiç görmemesi gereken modelleri (ör. bordro) siz
ekleyin. Listeden çıkardığınız bir model, güncellemeyle geri gelmez.
