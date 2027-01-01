==========================
BigMCP — Odoo MCP Sunucusu
==========================

`English <README.rst>`_ | **Türkçe**

    Odoo'nuzu Claude gibi yapay zekâ asistanlarına açan köprü. Asistan,
    Odoo'daki modelleri ve alanları kendisi keşfeder; kayıtları arar, okur,
    sohbetin içinde tablo ve kart olarak gösterir ve — izin verdiğiniz ölçüde —
    oluşturur ya da günceller. Her işlem, bağlanan
    kullanıcının **kendi Odoo yetkileriyle** yapılır: kullanıcı neyi
    göremiyorsa asistan da göremez.

- **Teknik adı:** ``bigmcp``
- **Odoo sürümü:** 19 (sürüm değişiklikleri: ``CHANGELOG.rst``)
- **Bağımlılıklar:** ``api_doc`` ve ``attachment_indexation`` (ikisi de Odoo
  ile gelir)
- **Lisans:** LGPL-3
- **Yazar:** BigLogic — https://biglogic.tech

.. contents::
   :local:
   :depth: 2

----

1. MCP Nedir, Bu Modül Ne Yapar?
================================

**MCP (Model Context Protocol)**, yapay zekâ asistanlarının dış sistemlere
bağlanmasını sağlayan ortak bir dildir. Nasıl bir yazıcı sürücüsü sayesinde her
program aynı yazıcıya yazdırabiliyorsa, MCP sayesinde de Claude Desktop, Claude
Code ya da MCP destekleyen başka bir asistan aynı Odoo'ya bağlanabilir.

BigMCP, Odoo'nuzun ``/mcp`` adresinde böyle bir bağlantı noktası açar. Asistan
bağlandığında her modelde çalışan genel araçlar görür:

======================  =======================================================
Araç                    Ne yapar?
======================  =======================================================
``list_models``         Kullanıcının görebildiği modelleri (Müşteri, Satış
                        Siparişi, Fatura…) modüle göre gruplayarak listeler.
``describe_model``      Bir modelin alanlarını, metotlarını, kullanıcının o
                        modeldeki yetkisini (oluşturma, değiştirme, silme) ve
                        modele yazılmış MCP notlarını gösterir.
``describe_method``     Tek bir metodun ne yaptığını ve parametrelerini
                        açıklar.
``search_read``         Kayıt arar ve okur (toplam sayı + bir sayfa kayıt).
``call_read_method``    Sayım, toplam, sıralama ve yalnızca okuyan diğer
                        metotlar.
``read_file``           Odoo'da kayıtlı bir dosyanın (PDF, Word, Excel…)
                        yazısını okur.
``record_actions``      Bir kayıtta o an yapılabilecek adımları (formunun
                        üstündeki butonları) listeler.
``record_history``      Bir kayıtta hangi alanı kimin, ne zaman değiştirdiğini
                        eski ve yeni değeriyle gösterir. Yalnızca Odoo'nun
                        geçmişini tuttuğu alanlar için.
``odoo_show``           Kayıtları sohbetin içinde tablo ya da kart olarak
                        gösterir (bölüm 5).
``odoo_summary``        Toplamları ve grupları sohbetin içinde gösterir
                        (bölüm 5.6).
``create_with_form``    Bilgisi eksik yeni bir kayıt için sohbette form açar
                        (bölüm 5.5).
``create_records``      Kayıt oluşturur.
``update_records``      Var olan kayıtların alanlarını değiştirir: hepsine
                        aynı ya da her birine farklı değer yazar.
``delete_records``      Kayıtları kalıcı olarak siler.
``call_method``         Sipariş onaylama, fatura doğrulama gibi iş adımlarını
                        çalıştırır.
======================  =======================================================

Son dört araç **veri değiştirir**. Claude'da her birine ayrı ayrı izin
verebilmeniz için her değişiklik türünün kendi aracı vardır (bölüm 4.2).

Böylece asistana "Bu ay İstanbul'daki müşterilere kesilen faturaların toplamı
ne?" diye sorduğunuzda asistan önce fatura modelini bulur, alanlarını inceler,
sonra doğru sorguyu kendisi kurar. Her iş akışı için ayrı bir araç yazılması
gerekmez.

Sizin yapacağınız üç şey var:

1. Modülü kurmak ve kullanıcılara **MCP yetkisi** vermek.
2. Her kullanıcı için bir **API anahtarı** üretip asistana tanıtmak.
3. (İsteğe bağlı ama önerilir) **MCP notları** ile asistana şirketinize özgü
   kuralları öğretmek (bkz. bölüm 6).

----

2. Kurulum
==========

2.1 Ön koşullar
---------------

- Odoo 19.
- Odoo'nun, asistanın çalıştığı yerden erişilebilir bir adresi
  (ör. ``https://odoo.sirketiniz.com``). Claude.ai gibi bulut asistanları için
  bu adres internetten ulaşılabilir olmalıdır; Claude Desktop ya da Claude Code
  ile kendi ağınızdaki bir Odoo'ya da bağlanabilirsiniz.
- **HTTPS** şiddetle önerilir: API anahtarı her istekte gönderilir.

2.2 Modülü kurma
----------------

1. ``bigmcp`` klasörünü Odoo'nun addons yoluna kopyalayın.
2. Odoo sunucusunu yeniden başlatın.
3. Geliştirici modunu açın (**Ayarlar > Geliştirici Araçlarını Etkinleştir**)
   ve **Uygulamalar > Uygulama Listesini Güncelle**'ye tıklayın.
4. Uygulamalar'da **BigMCP** araması yapıp **Kur**'a basın.

Kurulumla birlikte Odoo ile gelen iki modül de otomatik olarak etkinleşir:
``api_doc`` (API dokümantasyonu) ve ``attachment_indexation`` (dosyaların
yazısını okur).

Modülü daha sonra güncellediğinizde Odoo sunucusunu yeniden başlatın, ardından
Uygulamalar'da BigMCP için **Yükselt**'e basın.

2.3 Kullanıcıya MCP yetkisi verme
---------------------------------

Asistanla bağlanacak her kullanıcıya MCP rolü verilmelidir; rolü olmayan bir
kullanıcı geçerli bir anahtarla bile bağlanamaz.

1. **Ayarlar > Kullanıcılar ve Şirketler > Kullanıcılar**'ı açın.
2. Kullanıcı formunda **MCP Server** başlığı altındaki **MCP Role** alanını
   seçin:

   =================  ============================================================
   Rol                Yetki
   =================  ============================================================
   *(boş)*            MCP üzerinden bağlanamaz.
   **MCP Read-only**  Bağlanabilir ama yalnızca okur. Veri değiştirebilecek
                      çağrılar, kullanıcı aynı değişikliği Odoo'da yapabilse
                      bile reddedilir; kartlarda işlem butonu görünmez.
   **MCP User**       Veri de değiştirebilir. Odoo erişim hakları her çağrıda
                      aynen uygulanır.
   **MCP Admin**      MCP User'ın yapabildiklerine ek olarak ayarları, notları,
                      hazır komutları ve kart düzenlerini yönetir, değişiklik
                      kaydını görür.
   =================  ============================================================

3. Kaydedin.

**Ayarlar** uygulamasına tam erişimi olan yöneticiler otomatik olarak
**MCP Admin** olur; onlar için ek bir işlem gerekmez.

.. note::

   MCP yetkisi, kullanıcıya yeni bir veri erişimi **vermez**. Kullanıcı Odoo
   arayüzünde hangi kayıtları görüp düzenleyebiliyorsa asistan da tam olarak
   onları görüp düzenleyebilir. Bu yüzden asistana geniş yetkili bir yönetici
   hesabı yerine, gerçekten ihtiyaç duyulan yetkilere sahip bir kullanıcı
   hesabı bağlamak en güvenli yoldur.

2.4 API anahtarı üretme
-----------------------

API anahtarı, asistanın Odoo'ya "ben bu kullanıcıyım" demesini sağlayan bir
şifredir. Her kullanıcı kendi anahtarını kendi profilinden üretir:

1. Sağ üstteki kullanıcı adınıza tıklayıp **Tercihler** (*My Profile*)'i açın.
2. **Güvenlik** (*Security*) sekmesine geçin.
3. **API Anahtarı Ekle** (*Add API Key*) düğmesine basın; Odoo önce şifrenizi
   yeniden sorar.
4. Bir **açıklama** yazın (ör. ``Claude Desktop``) ve bir **süre** seçin.
   Süre dolunca anahtar kendiliğinden geçersiz olur; yeni anahtar üretmeniz
   yeterlidir. Süresiz anahtarı yalnızca yöneticiler oluşturabilir.
5. Odoo anahtarı **yalnızca bir kez** gösterir. Kopyalayıp güvenli bir yerde
   saklayın; pencereyi kapattıktan sonra bir daha görüntülenemez.

Anahtarı kaybederseniz ya da ele geçirildiğinden şüphelenirseniz aynı ekrandan
silip yenisini üretin.

.. warning::

   API anahtarı, şifreniz kadar değerlidir. E-posta ya da sohbetle
   paylaşmayın; yalnızca bağlanacağınız asistanın ayarına yazın.

2.5 Asistanı Odoo'ya bağlama
----------------------------

Asistana üç bilgi verilir:

=================  ============================================================
Bilgi              Değer
=================  ============================================================
Sunucu adresi      ``https://odoo.sirketiniz.com/mcp``
Bağlantı türü      Streamable HTTP (bazı istemciler sadece "HTTP" der)
Kimlik doğrulama   ``Authorization: Bearer <API anahtarınız>`` başlığı
=================  ============================================================

**claude.ai ve Claude Desktop (bağlayıcı).** Claude, Odoo'ya kendi
sunucularından bağlanır; bu yüzden Odoo'nuz **internetten, HTTPS ile ve 443
numaralı porttan** erişilebilir olmalıdır. Bu, Claude Desktop için de geçerlidir.

1. Claude'da **Settings > Connectors**'ı açın, **+ Add**'e basıp **Add custom
   connector**'ı seçin.
2. Sunucu adresini (``https://odoo.sirketiniz.com/mcp``) yazıp devam edin.
3. **Sign-in method** olarak **API key**'i seçin, anahtarınızı yapıştırın ve
   **Send as** altında **Authorization: Bearer**'ı seçin. Ekranınızda bunun
   yerine **Request headers** görünüyorsa ``Authorization`` başlığını seçip
   değerine ``Bearer BURAYA_API_ANAHTARI`` yazın; baştaki ``Bearer`` kelimesi
   de gereklidir.
4. **Add**'e basın.

Anahtar sonradan değiştirilemez: süresi dolunca bağlayıcıyı kaldırıp yeni
anahtarla yeniden ekleyin.

.. warning::

   Claude'un **Team ve Enterprise** planlarında bağlayıcıyı kurum sahibi bütün
   kurum için ekler ve **herkes o tek anahtarı kullanır**. Yani bütün
   çalışanlar aynı Odoo kullanıcısının yetkileriyle ve onun adıyla işlem yapar.
   Yalnızca herkesin sahip olabileceği yetkileri taşıyan bir hesap, tercihen
   **MCP Read-only** rolüyle kullanın. Herkesin kendi yetkisiyle çalışması
   gerekiyorsa aşağıdaki yöntemlerle kendi anahtarlarıyla bağlansınlar.

**Claude Code** (terminal) için tek komut yeterlidir::

    claude mcp add --transport http odoo https://odoo.sirketiniz.com/mcp \
        --header "Authorization: Bearer BURAYA_API_ANAHTARI"

**Kendi ağınızdaki Odoo için Claude Desktop.** Odoo'nuza internetten
erişilemiyorsa ``claude_desktop_config.json`` dosyasına aşağıdaki bloğu ekleyin
(Ayarlar > Geliştirici > Yapılandırmayı Düzenle). Bu durumda bağlantı
bilgisayarınızdan kurulur; bilgisayarda Node.js kurulu olmalıdır::

    {
      "mcpServers": {
        "odoo": {
          "command": "npx",
          "args": [
            "-y", "mcp-remote",
            "https://odoo.sirketiniz.com/mcp",
            "--header", "Authorization:${ODOO_AUTH}"
          ],
          "env": {
            "ODOO_AUTH": "Bearer BURAYA_API_ANAHTARI"
          }
        }
      }
    }

Dosyayı kaydedip Claude Desktop'ı tamamen kapatıp açın. Sohbet ekranındaki
araçlar menüsünde ``odoo`` adlı bir sunucu görünmelidir.

Başka bir MCP istemcisi kullanıyorsanız yukarıdaki üç bilgiyi o istemcinin
"uzak MCP sunucusu" ekranına girin. İstemcinin özel bir **Authorization**
başlığı gönderebilmesi gerekir; yalnızca OAuth destekleyen istemciler BigMCP'ye
doğrudan bağlanamaz.

2.6 Bağlantıyı test etme
------------------------

Asistanı kurmadan önce bağlantıyı denemek isterseniz, bir terminalden::

    curl -X POST https://odoo.sirketiniz.com/mcp \
      -H "Authorization: Bearer BURAYA_API_ANAHTARI" \
      -H "Content-Type: application/json" \
      -d '{"jsonrpc":"2.0","id":1,"method":"ping"}'

Her şey yolundaysa yanıt ``{"jsonrpc": "2.0", "id": 1, "result": {}}`` olur.
Olası hatalar için bölüm 10'a bakın.

Asistan tarafında ise ilk deneme için şu sorular uygundur:

- "Odoo'da hangi modüller kurulu, satışla ilgili modelleri listele."
- "En son oluşturulmuş 5 müşteriyi adı ve şehriyle göster."
- "Bu ayın satış siparişlerini göster." (sohbette tablo açılır)
- "Bu ayın satışlarını müşteriye göre özetle."

2.7 Desteklenen MCP sürümleri
-----------------------------

MCP protokolü 2026-07-28 revizyonuyla el sıkışmasız, "her istek kendi
sürümünü taşır" modeline geçti. BigMCP her iki modeli de aynı adreste sunar;
bağlanan istemci hangisini konuşursa onunla anlaşılır:

=======================================  ================================================
İstemci                                  Sonuç
=======================================  ================================================
2026-07-28 ve sonrası (modern)           Çalışır. ``server/discover`` ile sürüm ve
                                         yetenekler alınır, her istek kendi başına
                                         doğrulanır.
2025-11-25, 2025-06-18, 2025-03-26       Çalışır. ``initialize`` el sıkışması yapılır,
(el sıkışmalı)                           istemcinin istediği sürüm geri bildirilir.
Her iki modeli deneyen (çift çağlı)      Çalışır. İstemci önce modern isteği dener ve
                                         başarılı olur; eski yola düşmesi gerekmez.
=======================================  ================================================

Kullanıcı olarak yapmanız gereken bir şey yok; bu ayrım istemciyle sunucu
arasında kendiliğinden çözülür.

----

3. Ayarlar
==========

**Ayarlar > BigMCP** sayfasında üç ayar bulunur (sol menüde modülün ikonuyla
listelenir; yalnızca **MCP Admin** rolündekiler görür):

- **MCP Cache Duration (minutes)** — istemcinin araç listesini, genel notları ve
  hazır komutları yeniden sormadan ne kadar süre kullanabileceği (3.1).
- **MCP Allowed Origins** — tarayıcıdan gelen bağlantılara hangi sitelerin
  izinli olduğu (3.2).
- **MCP Blocked Models** — hangi modellerin asistanlara tamamen kapalı olduğu
  (3.3).

3.1 Önbellek süresi (MCP Cache Duration)
----------------------------------------

Asistan istemcisi her sohbette, bazen her mesajda "hangi araçlar var, sunucu
talimatları ne?" diye sorar. Bu cevaplar nadiren değişir; o yüzden BigMCP
istemciye "bu cevabı şu kadar dakika sakla, yeniden sorma" der. Varsayılan
**10 dakika**.

Süre; araç listesini (yalnızca modülün yeni sürümüyle değişir), **genel MCP
notlarını** ve **hazır komutları** etkiler. Yani yeni yazdığınız bir genel not
ya da komut, asistana en geç bu süre kadar gecikmeyle ulaşır. Model ve metot
notları bundan etkilenmez; onlar her incelemede taze gider.

- Notları sık düzenliyor ve hemen etkisini görmek istiyorsanız süreyi
  kısaltın (ör. 1).
- Not değişikliği nadirse ve istemci trafiğini azaltmak istiyorsanız uzatın
  (ör. 60).
- Boş bırakmak ya da ``0`` yazmak varsayılan 10 dakikaya döndürür; önbelleği
  tamamen kapatmanın yolu yoktur, 1 dakika en kısa pratik değerdir.

Bu süre yalnızca 2026-07-28 ve sonrası istemcilerde kullanılır; eski
istemciler bu bilgiyi almaz ve her seferinde sorar.

3.2 İzinli kaynaklar (MCP Allowed Origins)
------------------------------------------

Bir web sayfası, kullanıcının tarayıcısı üzerinden ``/mcp`` adresine istek
gönderebilir; tarayıcı bu isteğe sayfanın adresini (**Origin**) ekler.
MCP güvenlik kuralı, sunucunun bu adresi kontrol edip tanımadığı sitelerden
gelen istekleri reddetmesini (``403``) öngörür; böylece kötü niyetli bir site,
tarayıcınızdaki oturumu kullanarak Odoo'nuza erişemez. BigMCP bu kontrolü
**varsayılan olarak kapalı** tutar ve kararı size bırakır:

- **Yıldız (``*``, varsayılan):** her site kabul edilir; kontrol fiilen
  kapalıdır. Alanı boş bırakmak da bu anlama gelir.
- **Adres listesi:** virgülle ayrılmış siteler, ör.
  ``https://claude.ai, https://app.sirketiniz.com``. Yalnızca listedekiler ve
  Odoo'nun kendi adresi kabul edilir. Tarayıcı erişimini tamamen Odoo'nun
  kendi adresine kısıtlamak için listeye yalnızca o adresi yazın.

Claude Desktop, Claude Code ve sunucudan sunucuya bağlanan bağlayıcılar
Origin başlığı göndermez; onlar bu ayardan hiçbir durumda etkilenmez. Kontrolü
açmak istiyorsanız (adres listesi girerseniz) kullandığınız tarayıcı tabanlı
MCP istemcilerinin adreslerini listeye eklemeyi unutmayın; aksi halde ``403``
alırlar.

3.3 Kapalı modeller (MCP Blocked Models)
----------------------------------------

Asistanlar bu listedeki modellere, kullanıcının Odoo yetkisi ne olursa olsun,
hiç erişemez: modeller model listesinde görünmez ve bütün araçlar onları
reddeder. Kural MCP Admin rolündekiler ve Odoo içindeki yapay zekâ asistanı
(``bigai`` modülü) için de geçerlidir.

Modül güvenli bir başlangıç listesiyle gelir: sistem parametreleri, API
anahtarları, zamanlanmış işler, kayıt kuralları, erişim hakları, sunucu
eylemleri, modüller, giden posta sunucuları ve kullanıcı tanımlı varsayılanlar.
Asistanların hiç görmemesi gereken modelleri (ör. bordro) siz ekleyin. Listeden
çıkardığınız bir model, güncellemeyle geri gelmez.

----

4. Asistan Odoo'da Ne Yapabilir?
================================

4.1 Genel bakış
---------------

Bağlanan asistan, ilgili kullanıcının yetkileri dahilinde:

- **Okuyabilir:** kayıt arama, listeleme, sayma, gruplama ve toplama
  (ör. müşteri bazında ciro, ürün bazında stok).
- **Gösterebilir:** kayıtları sohbetin içinde, kullanıcının üzerinde doğrudan
  çalışabildiği tablo, kart ve özet ekranlarıyla açma (bölüm 5).
- **Yazabilir:** kayıt oluşturma ve güncelleme (yeni müşteri, teklif satırı
  ekleme, not düşme).
- **İş akışı çalıştırabilir:** teklif onaylama, fatura doğrulama, transfer
  tamamlama gibi Odoo'daki düğmelere karşılık gelen metotları çağırma.
- **Silebilir:** kullanıcı Odoo'da silebiliyorsa asistan da silebilir.

Arşivlenmiş kayıtlar, siz açıkça istemedikçe aramalara dahil edilmez. Resim ve
dosya alanları içerik yerine boyut olarak döner; böylece büyük dosyalar
asistanı yormaz.

4.2 Claude'daki izinler
-----------------------

Claude bir aracı çalıştırmadan önce onayınızı ister ve isterseniz o araca
sürekli izin vermenizi sağlar. Oluşturma, güncelleme, silme ve iş adımları ayrı
araçlar olduğu için birine verdiğiniz sürekli izin diğerini kapsamaz: sipariş
onaylamak için ``call_method`` aracına sürekli izin veren kullanıcıya, bir kayıt
silinmeden önce yine sorulur.

- Okuma araçlarına güvenle sürekli izin verebilirsiniz.
- ``delete_records`` için onayı açık bırakın.

Bu izinler kolaylık içindir, gerçek engel değildir; asıl güvence kullanıcının
Odoo yetkileridir (bölüm 9).

4.3 Dosya okuma
---------------

Asistan, Odoo'da kayıtlı dosyaların yazısını okuyabilir: PDF, Word (``.docx``),
Excel (``.xlsx``), PowerPoint (``.pptx``), OpenDocument, CSV, XML ve düz metin.
Örneğin "S00042 siparişine ekli sözleşmedeki teslim tarihi ne?" diye
sorabilirsiniz. Uzun dosyalar parça parça okunur.

**Taranmış belgeleri ve resimleri**, ayrıca eski ``.doc`` ve ``.xls``
biçimlerini okuyamaz. Bir PDF'in yalnızca bazı sayfaları taranmışsa bu
sayfaların numaraları asistana bildirilir; böylece belgeyi eksiksiz okuduğunu
sanmaz.

----

5. Sohbet İçinde Kayıtlarla Çalışma
===================================

Claude, Odoo kayıtlarını **sohbetin içinde** açabilir. Ekranı asistan yazmaz;
ekran Odoo'nun kendi verisinden çizilir ve üzerinde yaptığınız her şey kendi
Odoo yetkilerinizle çalışır. Ekranlar, claude.ai ve Claude Desktop gibi MCP Apps
destekleyen istemcilerde açılır; Claude Code gibi diğerleri bunun yerine kısa
bir metin özeti alır.

5.1 Tablo ve kartlar
--------------------

Kayıtları *göstermesini* isteyin: "Açık teklifleri göster". Birden fazla kayıt
tablo olarak, tek kayıt kartıyla açılır; kart tercih ederseniz "kart olarak
göster" deyin.

- Bir **satıra** tıklayınca kaydın kartı satırın altında açılır.
- **Sütun başlığına** tıklayınca tablo sıralanır; ikinci tıklama sırayı tersine
  çevirir.
- Uzun listelerde **Previous** ve **Next** ile sayfalar arasında geçilir.
- Kartın sağ üstündeki **Open in Odoo** bağlantısı kaydı Odoo'da açar.

5.2 Butonlar ve pencereler
--------------------------

Kartlarda, yöneticinin o model için seçtiği işlem butonları bulunur (ör.
tekliflerde **Confirm**). Buton yalnızca o kayıtta geçerliyken görünür; işlemden
sonra kart yenilenir.

Ek bilgi isteyen bir buton, Odoo penceresini **kartın içinde** açar: ör.
siparişin faturalama seçenekleri ya da bir fırsatın kaybedilme nedeni. Odoo'da
olduğu gibi, bir alanı değiştirince ona bağlı diğer alanlar da güncellenir.
Penceredeki butona basana kadar hiçbir işlem yapılmaz.

İçinde satır ya da dosya bulunan pencereler sohbette gösterilemez; kart bunun
yerine Odoo'da devam etmek için bir bağlantı verir.

5.3 Birden fazla kayıtta tek işlem
----------------------------------

Tabloda satırları işaretleyip altta çıkan butona basın, ör. **Confirm (3)**.
Sayı, işlemin işaretli kayıtlardan kaçına uygulanabildiğini gösterir. Bir
kaydın hatası diğerlerini durdurmaz; sonuç ve hatalar tablonun üstünde yazar.
Pencere açan butonlar kayıtlarda tek tek çalıştırılır.

5.4 Karttan düzenleme
---------------------

**Edit**, kartı üzerindeki alanlarla bir forma çevirir. Bunlardan Odoo'nun kendi
formunda o anda görünen ve değiştirilebilenleri değiştirebilirsiniz; onaylı
siparişte kilitli olan alan burada da kilitlidir.

- Kartta görünüyorlarsa sipariş, fatura ve transfer **satırları**
  değiştirilebilir, eklenebilir ve silinebilir (en fazla 50 satırlı
  kayıtlarda). Yeni satırın fiyatını boş bırakırsanız Odoo doldurur. Toplamlar
  kaydedince güncellenir.
- **Kimsenin değişikliği ezilmez.** Yalnızca sizin değiştirdiğiniz alanlar
  kaydedilir. Aynı alanı o sırada başkası da değiştirdiyse hiçbir şey
  kaydedilmez ve size bildirilir.

5.5 Yeni kayıt formu
--------------------

Yeni bir kayıt isteyip bazı bilgileri vermediğinizde ("Ada Ltd. adında müşteri
oluştur") asistan, bildikleri doldurulmuş bir form açabilir. Kayıt ancak siz
**Save**'e basınca oluşur. Aynı formu iki kez kaydetmek ikinci bir kayıt
oluşturmaz. Sipariş satırları ve dosyalar bu formda sorulmaz; satırları asistana
sohbette söyleyin.

5.6 Özetler
-----------

"Bu ayın satışlarını müşteriye göre özetle" gibi istekler, büyük rakamlar ve
gruplardan oluşan bir özet ekranı açar. Bir rakama ya da gruba tıklayınca
arkasındaki kayıtlar görünür. Rakamları asistan değil, Odoo hesaplar.

5.7 Notlar ve aktiviteler
-------------------------

Karttaki **Notes** bağlantısı kaydın son mesajlarını ve planlanan aktivitelerini
gösterir. İç not ekleyebilir, aktivite planlayabilir ve bir aktiviteyi
tamamlandı olarak işaretleyebilirsiniz. İç notlar müşteriye e-posta ile gitmez.

5.8 Kart düzenleri (yöneticiler için)
-------------------------------------

Kartta nelerin görüneceği **Ayarlar > Teknik > BigMCP > MCP Card Layouts**
ekranında belirlenir (geliştirici modu ve **MCP Admin** rolü gerekir). Sıfırdan
başlamanız gerekmez: bir model ilk kez gösterildiğinde, liste görünümündeki
sütunlarla bir düzen kendiliğinden oluşur.

- **Fields (alanlar):** ekleyin, çıkarın, sıralayın. Resimler ve satır alanları
  (ör. sipariş satırları) da eklenebilir. Satış siparişi, satın alma siparişi,
  fatura ve transferin yeni düzenlerinde satırlar hazır gelir; diğer modellerde
  ve eski düzenlerde elle ekleyin.
- **Buttons (butonlar):** **Add Form Buttons**, modelin Odoo formundaki
  butonları, pencere açanlar dahil, ekler. Gerekmeyenleri silin; butonun hangi
  kayıtlarda görüneceğini **Visible On** ile seçin, boş bırakırsanız her kayıtta
  görünür. Kartta yalnızca burada listelenen butonlara basılabilir.
- **Preview**, kartı gerçek kayıtlarla yeni sekmede gösterir. Butonlar
  önizlemede çalışmaz.

.. note::

   19.0.2.0.19 sürümünden önce oluşmuş düzenlerde pencere açan butonlar yoktur.
   Bu düzenlerde **Add Form Buttons**'a bir kez basın.

----

6. MCP Notları
==============

6.1 Not nedir, neden gerekir?
-----------------------------

Asistan Odoo'nun teknik yapısını kendisi keşfeder, ama **sizin** şirketinizin
kurallarını bilemez: "bayi" dediğinizde hangi müşteri etiketini kastettiğinizi,
siparişlerin neden iptal edilmemesi gerektiğini, hangi alanın aslında ne
anlama geldiğini. **MCP notu**, bu bilgiyi asistana aktarmanın yoludur:
Odoo'ya yazdığınız kısa bir açıklama, asistan ilgili konuya baktığında
otomatik olarak ona gösterilir.

Notlar, yapay zekâ için yazılmış kısa bir "şirket el kitabı" gibi düşünülebilir.
Kod yazmak gerekmez; düz cümleler yeterlidir.

6.2 Üç kapsam
-------------

Bir notun kime, ne zaman gösterileceği **Model** ve **Method** alanlarının
doldurulup doldurulmadığına göre belirlenir:

======================  ==========================================================
Kapsam                  Ne zaman gösterilir?
======================  ==========================================================
**Genel**               Model boş. Asistan bağlanır bağlanmaz, her sohbetin
(model yok)             başında gösterilir. Şirket geneli kurallar ve
                        terimler için.
**Model notu**          Model dolu, metot boş. Asistan o modeli incelediğinde
                        (``describe_model``) gösterilir. Alan anlamları,
                        durum kodları, "şunu yapma" uyarıları için.
**Metot notu**          Model ve metot dolu. Asistan o metodu incelediğinde
                        gösterilir; model notunda da "bu metot için not var"
                        diye işaret edilir. Tek bir işlemin kuralları için.
======================  ==========================================================

6.3 Not yazma
-------------

Notlar **Ayarlar > Teknik > BigMCP > MCP Notes** menüsündedir (Teknik menüsü
için geliştirici modunun açık olması gerekir). Yalnızca **MCP Admin** rolündeki
kullanıcılar yazıp düzenleyebilir.

1. **Yeni**'ye basın.
2. **Başlık**: notun kısa adı. Asistana ``- Başlık: içerik`` biçiminde
   gösterilir; başlık da bilgi taşır, anlamlı seçin.
3. **Model**: ilgili modeli seçin ya da genel not için boş bırakın.
4. **Metot**: Model seçildiyse görünür. Tek bir metodu hedefliyorsanız teknik
   adını yazın (ör. ``action_confirm``, ``unlink``).
5. **Sıra**: Aynı kapsamdaki notların gösterim sırası; küçük sayı önce gelir.
6. **İçerik**: asistanın bilmesi gerekenler.
7. Kaydedin. Not, asistanın bir sonraki bağlantısında ya da model
   incelemesinde devreye girer; sunucuyu yeniden başlatmak gerekmez.

Modül, kurulumla birlikte **ORM vocabulary** adlı bir genel not getirir
(create = ekle, write = güncelle, unlink = sil…). Dokunmanız gerekmez; isterseniz
düzenleyebilirsiniz.

6.4 Örnekler
------------

**Genel not — şirket terimleri**

  :Başlık: Company glossary
  :Model: *(boş)*
  :İçerik: "Bayi" means a partner tagged with the category "Dealer"
           (res.partner.category). "Merkez" is the company
           "Biglogic Merkez" (company id 1). Amounts are in TRY unless the
           record says otherwise; prices exclude VAT.

**Genel not — davranış kuralı**

  :Başlık: Ask before changing data
  :Model: *(boş)*
  :İçerik: Before creating, updating or deleting any record, summarise what
           will change and wait for the user's explicit confirmation. Never
           delete records: archive them instead (write active = false).

**Model notu — satış siparişi**

  :Başlık: Order states
  :Model: Sales Order (``sale.order``)
  :İçerik: state 'draft' and 'sent' are quotations, 'sale' is a confirmed
           order, 'cancel' is cancelled. "Open orders" means state = 'sale'
           with invoice_status != 'invoiced'. The custom field
           x_project_code holds the customer's project reference and is
           mandatory for dealers.

**Model notu — müşteri**

  :Başlık: Customer vs vendor
  :Model: Contact (``res.partner``)
  :İçerik: Customers have customer_rank > 0, vendors have supplier_rank > 0.
           Use company_type = 'company' for companies; individual contacts of
           a company have parent_id set. Phone numbers are stored in 'phone';
           there is no separate mobile field.

**Metot notu — sipariş onaylama**

  :Başlık: Confirmation rule
  :Model: Sales Order (``sale.order``)
  :Metot: ``action_confirm``
  :İçerik: Only confirm an order when the user asks for it explicitly and the
           order has at least one line. Confirmation creates a delivery and
           cannot be undone from the assistant; tell the user this first.

**Metot notu — silme yasağı**

  :Başlık: Do not delete invoices
  :Model: Journal Entry (``account.move``)
  :Metot: ``unlink``
  :İçerik: Posted invoices must never be deleted; legal numbering would break.
           Use button_draft + button_cancel to cancel, or create a credit note
           with action_reverse.

6.5 İyi not yazma ipuçları
--------------------------

- **Kısa ve kesin yazın.** Her notun içeriği asistanın belleğinde yer kaplar;
  gereksiz uzun notlar hem maliyet hem dikkat dağıtır.
- **Asistanın diliyle yazın.** Not hangi dilde yazılırsa asistan o dili
  okur; teknik adları (``sale.order``, ``action_confirm``) olduğu gibi
  bırakın.
- **Doğru kapsamı seçin.** Her sohbette gerekmeyen bir bilgiyi genel not yapmayın;
  ilgili modele ya da metoda bağlayın. Genel notlar her bağlantıda gönderilir.
- **Yasakları açıkça yazın.** "Şunu yapma" cümleleri asistanın en iyi
  uyduğu talimatlardır. Ancak bunlar birer ricadır, gerçek engel değildir;
  kesin yasaklar için Odoo yetkilerini ya da kapalı modelleri kullanın
  (bölüm 9).
- **Kullanıcıyı gözlemleyin.** Asistan bir soruyu yanlış anladığında ya da
  yanlış alanı kullandığında, o yanlışı düzelten bir not yazın. Notlar bu
  şekilde zamanla olgunlaşır.

----

7. Hazır Komutlar (MCP Prompts)
===============================

**Hazır komut**, kullanıcının her seferinde yazmak yerine asistanında listeden
seçtiği bir istektir, ör. "Haftalık satış özeti". Siz bir kez iyi yazarsınız,
herkes aynı kalitede sonuç alır. Komut fazladan yetki vermez: asistan işi, komutu
çalıştıran kullanıcının yetkileriyle yapar.

Komutları bütün MCP kullanıcıları görür; yalnızca **MCP Admin** rolündekiler
düzenler: **Ayarlar > Teknik > BigMCP > MCP Prompts**.

1. **Title**: kullanıcının gördüğü ad. **Code** bundan üretilir.
2. **Description**: komutun ne yaptığını anlatan tek cümle.
3. **Prompt Text**: asistana gönderilen mesaj. Değer gelecek yere
   ``{{ period }}`` gibi bir yer yazın.
4. **Arguments**: metindeki her ``{{ … }}`` için bir satır; kullanıcıya
   gösterilecek açıklaması ve zorunlu olup olmadığı.

Örnek:

  :Title: Haftalık satış özeti
  :Prompt Text: {{ period }} içinde onaylanan satış siparişlerini özetle: toplam
                tutar, en büyük 5 müşteri ve bir önceki döneme göre değişim.
  :Arguments: ``period`` — Dönem, ör. bu hafta ya da geçen ay

Claude Code'da hazır komut bir eğik çizgi komutudur:
``/mcp__odoo__haftalik-satis-ozeti``. Buradaki ``odoo``, sunucuya verdiğiniz
addır.

----

8. Değişiklik Kaydı (MCP Change Log)
====================================

**Ayarlar > Teknik > BigMCP > MCP Change Log**, asistan üzerinden yapılan ve
veri değiştiren ya da değiştirebilecek her çağrıyı listeler: tarih, kullanıcı,
araç, model, metot, argümanlar ve sonuç. Reddedilen ve hata veren denemeler de
kırmızı satır olarak görünür; okuma çağrıları kaydedilmez. Odoo içindeki yapay
zekâ asistanının değişiklikleri de burada yer alır.

Odoo'nun kendi geçmişi bir kaydı yalnızca *kimin* değiştirdiğini gösterir; bu
liste değişikliğin bir asistan üzerinden yapıldığını da gösterir. Şifre ve
anahtarlar maskelenir. Kaydı yalnızca MCP Admin rolündekiler görür, kimse
satırları değiştiremez ya da silemez.

----

9. Güvenlik Notları
===================

- **Her çağrı, anahtarın sahibi kullanıcı olarak çalışır.** Erişim hakları ve
  kayıt kuralları Odoo arayüzündeki gibi uygulanır. Asistana verilen hesap ne
  kadar yetkiliyse asistan o kadar şey yapabilir; en az yetkili uygun hesabı
  tercih edin.
- **MCP rolü şarttır.** Rolü olmayan kullanıcı, geçerli anahtarla bile
  reddedilir. Bir kullanıcının asistan erişimini kesmek için rolü boşaltmak
  yeterlidir; anahtarını silmeye gerek yoktur.
- **Yalnızca bilgi alacaklara MCP Read-only verin.** Bu rol sadece MCP
  araçlarını sınırlar; aynı API anahtarı XML-RPC gibi başka bir yoldan
  kullanılırsa kullanıcının Odoo yetkileri geçerlidir.
- **Hassas modelleri kapatın.** Hiçbir asistanın görmemesi gerekenleri **MCP
  Blocked Models** listesine ekleyin (bölüm 3.3).
- **Ortak anahtara dikkat edin.** Claude'un Team ve Enterprise planlarında bütün
  kurum tek bir bağlayıcının anahtarını kullanır (bölüm 2.5).
- **Anahtarlara süre verin.** Süresi dolan anahtar kendiliğinden kapanır.
  Çalışan ayrılınca ya da cihaz kaybolunca anahtarı profil ekranından silin.
- **HTTPS kullanın.** Anahtar her istekte başlık olarak gider.
- **MCP notları bir engel değildir.** Asistan nota uymayabilir; gerçek
  kısıtlamaları Odoo yetkileriyle kurun.
- **Değişiklikler izlenebilir.** Veri değiştirebilecek çağrılar değişiklik
  kaydında tutulur (bölüm 8); her araç çağrısı ayrıca kullanıcı, araç ve
  parametreleriyle Odoo sunucu günlüğüne yazılır. Gizli değerler ikisinde de
  maskelenir.

----

10. Sorun Giderme
=================

=====================================================  ==============================================
Belirti                                                Çözüm
=====================================================  ==============================================
``401 Invalid apikey``                                 Anahtar yanlış, silinmiş ya da süresi dolmuş.
                                                       Yeni anahtar üretin. Başlığın
                                                       ``Bearer`` + boşluk + anahtar biçiminde
                                                       olduğundan emin olun.
``401 User not authenticated``                         İstek hiç Authorization başlığı taşımıyor.
                                                       İstemci ayarındaki başlığı kontrol edin.
``403 User has no MCP role``                           Kullanıcıya bir MCP rolü verin
                                                       (bölüm 2.3).
``403 Origin not allowed``                             İstek bir tarayıcıdan geliyor ve sitesi
                                                       izinli değil. Adresi **MCP Allowed
                                                       Origins** ayarına ekleyin (bölüm 3.2).
``400 Unsupported protocol version``                   İstemci BigMCP'nin bilmediği bir MCP
                                                       sürümü istiyor. Cevaptaki ``supported``
                                                       listesi desteklenenleri gösterir;
                                                       istemciyi güncelleyin.
``400 Header mismatch``                                İstemci modern sürümün zorunlu
                                                       başlıklarını eksik ya da hatalı
                                                       gönderiyor; istemci tarafı sorunudur.
``404 Method not found``                               Modern istemci, BigMCP'nin sunmadığı bir
                                                       işlev istedi (ör. abonelik). Araçlar, hazır
                                                       komutlar ve gömülü ekranlar desteklenir.
"Your MCP access is read-only"                         Kullanıcı **MCP Read-only** rolünde. Veri
                                                       değiştirebilmesi gerekiyorsa **MCP User**
                                                       verin.
"…closed to MCP clients"                               Model **MCP Blocked Models** listesinde
                                                       (bölüm 3.3).
Claude sunucuya ulaşamıyor                             Bağlayıcı için adres internete 443
                                                       numaralı porttan açık olmalıdır
                                                       (bölüm 2.5).
Kayıtlar tablo ya da kart yerine metin olarak geliyor  İstemci gömülü ekranları desteklemiyor
                                                       (ör. Claude Code) ya da bağlantı son
                                                       güncellemeden önce kurulmuş: yeniden
                                                       bağlanıp yeni bir sohbet açın.
Kartta bir buton görünmüyor                            Kart düzeninde yok, **Visible On** koşulu
                                                       o kaydı kapsamıyor ya da kullanıcı salt
                                                       okunur rolde (bölüm 5.8).
Kartta **Edit** yok                                    Kullanıcı kaydı Odoo'da değiştiremiyor ya
                                                       da karttaki alanların hiçbiri o anda
                                                       değiştirilebilir değil.
"This window was already used" ya da "has expired"     Yeni bir pencere açmak için karttaki
                                                       butona yeniden basın.
Asistan bir dosyayı okuyamıyor                         Dosya taranmış, resim ya da eski ``.doc`` /
                                                       ``.xls`` biçiminde (bölüm 4.3).
Asistan bir modeli bulamıyor                           Kullanıcının o modele okuma yetkisi yok,
                                                       model kapalı (bölüm 3.3) ya da asistan
                                                       yanlış terimle arıyor. Teknik adı
                                                       söyleyin (ör. faturalar ``account.move``)
                                                       ya da bir genel notla terimi tanımlayın.
Asistan şirket kurallarını bilmiyor                    İlgili bilgiyi MCP notu olarak yazın
                                                       (bölüm 6).
Claude Desktop sunucuyu göstermiyor                    Yapılandırma dosyasının geçerli JSON
                                                       olduğundan, Node.js'in kurulu olduğundan ve
                                                       uygulamanın tamamen kapatılıp açıldığından
                                                       emin olun.
=====================================================  ==============================================
