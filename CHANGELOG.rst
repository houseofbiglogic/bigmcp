=========
Changelog
=========

19.0.2.0.14 (2026-12-14)
========================

- **MCP üzerinden yapılan değişikliklerin kaydı.** Yeni **MCP Change Log**
  ekranı, MCP araçlarıyla yapılan ya da denenen ve veri değiştirebilecek her
  çağrıyı gösterir: tarih, kullanıcı, model, yöntem, argümanlar ve sonuç.
  Reddedilen denemeler de (salt okunur kullanıcı, kapalı model) kırmızı
  satır olarak görünür; okuma çağrıları kaydedilmez. Claude gibi dış
  istemcilerin yanında Odoo içindeki yapay zekâ asistanının değişiklikleri
  de kaydedilir. Şifre ve anahtar gibi gizli değerler kayda yazılmaz.
  Kayıtları yalnızca MCP Admin görür; kimse değiştiremez ya da silemez.
- **Menüler tek yerde.** MCP Notes, MCP Card Layouts ve yeni MCP Change Log
  menüleri **Ayarlar > Teknik > BigMCP** altında toplandı.
- Sunucu günlüğündeki istek satırları, çağrının kart ekranından mı
  (``caller=view``) yoksa asistandan mı geldiğini gösterir.

19.0.2.0.13 (2026-12-14)
========================

- **Salt okunur MCP rolü.** Kullanıcı formundaki MCP rolüne **MCP
  Read-only** kademesi eklendi (Read-only < User < Admin). Bu roldeki
  kullanıcı asistanla Odoo'daki verileri okuyabilir ama Odoo'da yazma hakkı
  olsa bile MCP üzerinden hiçbir şeyi değiştiremez: ``call_method`` yalnızca
  okuma yöntemlerinde çalışır, kartlarda buton gösterilmez. Mevcut MCP User
  kullanıcılarının yetkisi değişmez.
- **Kapalı modeller.** **Ayarlar > BigMCP > Security** altındaki yeni **MCP
  Blocked Models** alanında seçilen modeller asistanın model listesinde
  görünmez ve hiçbir araçla okunamaz ya da değiştirilemez; kural MCP Admin
  ve Odoo içindeki yapay zekâ asistanı için de geçerlidir. Güvenli bir
  başlangıç listesiyle gelir: sistem parametreleri, API anahtarları,
  zamanlanmış işler, kayıt kuralları, erişim hakları, sunucu eylemleri,
  modüller ve giden posta sunucuları. Listeden çıkarılan model sonraki
  güncellemelerde geri gelmez.

19.0.2.0.12 (2026-12-14)
========================

- **Kartlarda resim.** Kart düzenine resim alanları da eklenebilir; resim
  küçültülerek kartta gösterilir, resmi olmayan kayıtta satır hiç çıkmaz.
  Otomatik oluşturulan düzende model ``image_128`` alanına sahipse resim
  kartın en üstüne gelir. Resim olmayan dosya alanları düzene eklenemez.
- **Kart önizlemesi.** Kart düzeni formundaki **Preview** butonu, modelin
  ilk kayıtlarını Claude'daki kart ekranının aynısıyla yeni sekmede
  gösterir; butonlar önizlemede çalışmaz.
- **Kart verisi asistanın bağlamına girmez.** Ekran verisi artık araç
  sonucunun ``_meta`` alanında gönderilir; ``structuredContent`` alanını
  modele veren istemcilerde (ör. MCPJam) bir kart gösterimi on binlerce
  token harcıyordu. Asistana yalnızca kısa metin özeti gider; resimler bu
  özete de girmez.
- Ekran verisi yalnızca kart çizebildiğini bildiren istemcilere gönderilir:
  yeni protokolde her istekte, eski protokolde bağlantı başında verilen
  oturum kimliğiyle (``Mcp-Session-Id``) ayırt edilir. Kart çizemeyen
  istemciler (ör. Claude Code) yalnızca özeti alır.

19.0.2.0.11 (2026-12-08)
========================

- **Kart düzenleri Odoo'dan yönetilir.** Yeni **Ayarlar > Teknik > MCP Card
  Layouts** ekranında (MCP Admin) her model için kartta gösterilecek alanlar
  ve butonlar belirlenir. Düzeni sıfırdan kurmak gerekmez: ``odoo_show`` bir
  modelde ilk kez çağrıldığında ya da ekranda model seçildiğinde alanlar
  modelin liste görünümünden otomatik gelir; yönetici yalnızca ekler,
  çıkarır ve sıralar.
- Butonlar için formdaki **Add Form Buttons**, modelin form başlığındaki
  butonları kurulu tüm dillerdeki etiketleriyle ekler; her butona filtre
  düzenleyicisiyle "hangi kayıtlarda görünsün" koşulu verilebilir. Satış
  siparişindeki **Confirm** butonu hazır gelir.
- Kartlarda evet/hayır, ondalıklı sayı ve çoklu ilişki (many2many) alanları
  da okunaklı biçimde gösterilir.
- **Kart verisi asistanın bağlamına girmez.** Ekran verisi yeniden yalnızca
  ``structuredContent`` içinde gönderilir; veriyi alamayan istemcide (Claude
  Desktop) ekran ``odoo_show`` aracını kendisi yeniden çağırır. Böylece her
  çağrıda harcanan token azalır.
- Karttaki bir buton, görünme koşulu o kayıt için sağlanmıyorsa artık
  çalıştırılamaz. ``odoo_show`` tek çağrıda en fazla 50 kayıt gösterir.
- Tanılama aracı ``ui_test`` ve test ekranı kaldırıldı.
- Düzeltmeler: modern protokolde araç sonucunun ``_meta`` alanı ezilmez;
  kart bileşen kimlikleri çakışmaz; ekrandaki çizim hataları tarayıcı
  konsoluna yazılır; ``resources/templates/list`` modern protokolde de
  cevaplanır.

19.0.2.0.10 (2026-12-07)
========================

- **Gömülü ekranın HTML'i modern protokolde eksiksiz döner.** 2026-07-28
  sürümüyle bağlanan istemcilere (claude.ai) ``resources/read`` cevabı artık
  zorunlu önbellek alanlarını (``ttlMs``, ``cacheScope``) da taşır. Bu
  alanların eksikliği, Claude'un ekranı açmamasının olası nedenlerinden
  biriydi.
- MCP istek günlüğünde istemcinin gömülü ekran desteği görünür: her satırda
  ``ui=`` alanı istemcinin bildirdiği MCP Apps uzantısını gösterir
  (``none``: istemci ekran desteği bildirmiyor, ``-``: istekte yetenek
  bilgisi yok).

19.0.2.0.9 (2026-12-07)
=======================

- **Araç sonuçları artık kesilmez.** Bir aracın cevabı ne kadar büyük olursa
  olsun asistana tam olarak gider; "Truncated… ask for fewer fields" notu
  kalktı. Böylece ``bigmcp.max_result_tokens`` parametresi 0 olduğunda her
  sonucun boş dönmesi sorunu da ortadan kalktı.
- Ayarlardaki **MCP Result Limit (tokens)** alanı kaldırıldı. Veritabanında
  kalan ``bigmcp.max_result_tokens`` sistem parametresi artık kullanılmaz,
  dilerseniz silebilirsiniz.
- ``_call_tool`` artık sonuç sınırı argümanı almaz; bu modülü kullanan
  bigai'nin de aynı anda güncellenmesi gerekir.

19.0.2.0.8 (2026-12-07)
=======================

- **Kartlar Claude Desktop'ta yeniden görünür.** Claude Desktop araç
  sonucunun ``structuredContent`` alanını gömülü ekrana iletmediği için kart
  ekranı boş kalıyordu. ``odoo_show`` artık A2UI mesajlarını ayrıca
  ``content`` içinde gömülü bir ``application/a2ui+json`` kaynağı olarak da
  gönderir; ekran önce ``structuredContent`` alanına, orada yoksa bu kaynağa
  bakar.
- Araç sonucunda ekran verisi bulunmazsa kart ekranı artık sessizce boş
  kalmaz; "The tool result carries no view data." uyarısını gösterir ve
  gelen alanları tarayıcı konsoluna yazar.

19.0.2.0.7 (2026-12-07)
=======================

- **Kartlar kullanıcının diliyle çizilir.** ``odoo_show`` ve ``odoo_action``
  artık bağlanan kullanıcının Odoo dil ve saat dilimi tercihleriyle çalışır:
  alan etiketleri, durum değerleri, tarihler ve tutarlar buna göre
  biçimlenir.
- Kart ekranının verisi (A2UI mesajları) araç sonucunun ``structuredContent``
  alanında gönderilir; asistana yalnızca kısa metin özeti gider. Böylece her
  ``odoo_show`` çağrısında ekran verisi asistanın bağlamına girip token
  harcamaz. Gömülü ``a2ui://`` kaynağı kaldırıldı.
- Gömülü ekranların adresleri ``ui://bigmcp/<sürüm>/records.html`` ve
  ``.../test.html`` biçimine geçti; önceki sürümlerin adresleri okunmaya
  devam eder. Tanılama ekranı artık her derlemede yerinde kalır.

19.0.2.0.6 (2026-12-07)
=======================

- **Gömülü ekran tanılama aracı.** Yeni ``ui_test`` aracı, hiçbir kütüphane
  içermeyen çok küçük bir test ekranı açar. Bir istemcide kart ekranı
  açılmadığında sorunun asıl uygulamada mı yoksa istemci ile sunucu
  arasındaki hatta mı olduğu böylece ayırt edilir.
- Sunucu, gelen her MCP isteğini Odoo günlüğüne tek satırla yazar: yöntem,
  araç adı ya da kaynak adresi, protokol sürümü ve Origin (argümanlar
  yazılmaz). İzin verilmeyen Origin nedeniyle reddedilen istekler uyarı
  olarak kaydedilir.

19.0.2.0.5 (2026-12-07)
=======================

- Gömülü kart ekranının kaynak adresi artık modül sürümünü taşır
  (``ui://bigmcp/a2ui-<sürüm>``). Claude ekranın HTML'ini adrese göre
  önbelleğe aldığından, her sürüm yeni bir adres ilan eder ve güncel ekran
  yeniden yüklenir; önceki sürümlerin adresleri de okunmaya devam eder.
- ``odoo_show`` araç tanımı, yalnızca eski biçimi okuyan istemciler için
  ``ui/resourceUri`` anahtarını da taşır. İki değişiklik de Claude'da
  kartların yerine çıkan "There was a problem displaying content" uyarısına
  karşı yapılan düzeltme denemesidir.
- **Kartlardaki metinler Markdown olarak çizilir** (``@a2ui/markdown-it``).
  Kayıt verisindeki ``*``, ``_``, ``#`` gibi karakterler biçimlendirme olarak
  yorumlanabilir.

19.0.2.0.4 (2026-12-07)
=======================

- Gömülü kart ekranı, Claude'un MCP Apps kılavuzunun doğrulandığı
  ``@modelcontextprotocol/ext-apps`` **1.x** serisiyle (1.7.5) yeniden
  derlendi. Claude Desktop'ta kartların yerine çıkan "There was a problem
  displaying content" uyarısına karşı yapılan düzeltme denemesidir; ekranın
  HTML dosyası da yaklaşık 1 MB'tan 840 KB'a indi.
- Gömülü ekran yüklenirken ya da çalışırken hata oluşursa artık boş çerçeve
  yerine hata metni ekranın içinde gösterilir.

19.0.2.0.3 (2026-12-07)
=======================

- **Kayıtlar sohbetin içinde kart olarak gösterilir** (MCP Apps). Yeni
  ``odoo_show`` aracı, istenen modelin kayıtlarını Claude'un içinde açılan
  gömülü bir ekranda etkileşimli kartlar halinde listeler; başlıkta
  "gösterilen / toplam" sayısı yazar. Asistan da ekranda ne gösterildiğini
  kısa bir özetle bilir. Arama, bağlanan kullanıcının erişim hakları ve kayıt
  kurallarıyla yapılır.
- **Kart üzerinde aksiyon butonları.** Kart düzeni tanımlı modellerde kayıt
  üzerinde doğrudan işlem yapılabilir: tekliflerde (``sale.order``) müşteri,
  tarih, tutar ve durum görünür, taslak/gönderilmiş tekliflerde **Confirm**
  butonu çıkar. Butona basıldığında yalnızca ilgili kart yerinde güncellenir.
  Butonları yalnızca gömülü ekran çalıştırabilir (``odoo_action``) ve yalnızca
  kart düzeninde tanımlı yöntemlere izin verilir. Düzeni olmayan modeller
  görünen adlarıyla, butonsuz listelenir.
- Sunucu artık ``resources/list`` ve ``resources/read`` isteklerine cevap
  verir ve MCP Apps arayüz uzantısını yetenekleri arasında ilan eder; gömülü
  ekranın HTML uygulaması bu yolla sunulur. Ekranlar A2UI v0.9 mesajlarıyla,
  dil modeli kullanılmadan kayıt verisinden üretilir.
- Arayüz araçları Claude Messages API araç listesine (``_anthropic_tools``)
  dahil edilmez; bu araçlar yalnızca MCP Apps destekleyen istemcilerde
  görünür.
- Gömülü ekranın kaynak kodu ``a2ui_app/`` klasöründedir; ``npm run build``
  ile ``static/a2ui/index.html`` dosyasına tek dosya olarak derlenir.

19.0.2.0.2 (2026-10-29)
=======================

- **Claude Messages API uyumu** (bigai modülü için altyapı). Araçlar artık
  Claude'un beklediği biçimde de verilebilir (``_anthropic_tools``): dört okuma
  aracı (``list_models``, ``describe_model``, ``describe_method``,
  ``search_read``) **strict** şemalı, yani asistan şema dışı argüman
  üretemez ve hatalı çağrı turları azalır. ``call_method`` serbest
  ``kwargs`` aldığı için strict dışında kalır.
- Şema sıkılaştırması: ``search_read`` aracının ``context`` alanı bilinen
  anahtarlarla sınırlandı (``lang``, ``tz``, ``active_test``, ``bin_size``,
  ``allowed_company_ids``); ``domain`` alanı artık tipsiz değil, operatörler
  ve ``[alan, operatör, değer]`` üçlüleri olarak tanımlı. MCP istemcileri
  aynı şemayı ``tools/list`` ile görür.
- Salt okunur çağrı tespiti tek yerde: ``_is_readonly_call`` genel ORM okuma
  metodlarını ve ``@api.readonly`` işaretli özel metodları tanır; bigai onay
  kararını buradan alır, böylece salt okunur özel metodlar gereksiz onay
  istemez.
- Araç sonucu sınırı çağrı başına verilebilir (``_call_tool`` için
  ``max_result_tokens``); ayar yine varsayılan sınırdır. Yönetici notları
  sunucu talimatlarından ayrı da alınabilir (``_notes_section``), böylece
  bağlanan asistan sabit metni önbellekte tutup yalnızca notlar değişince
  yeniler.

19.0.2.0.1 (2026-10-20)
=======================

- Çeviri altyapısı: ``i18n/bigmcp.pot`` şablonu ve **Türkçe** çeviri
  (``i18n/tr.po``, 39 terimin tamamı). Grup adları, MCP notu alanları ve
  ayar etiketleri Odoo Türkçe kullanıldığında çevrilmiş görünür.
- README artık iki dilli: ana ``README.rst`` İngilizce, Türkçe metin
  ``README.tr.rst``; her ikisinin başında dil bağlantısı. Manifestteki
  açıklama kaldırıldı, Uygulamalar sayfasındaki modül açıklaması da
  ``README.rst``'den gelir.

19.0.2.0.0 (2026-10-20)
=======================

- **MCP 2026-07-28 desteği.** Sunucu artık çift çağlı: aynı ``/mcp`` adresi hem
  el sıkışmasız modern istemcilere (her istekte ``_meta`` ile sürüm ve
  yetenekler, yeni ``server/discover`` çağrısı, sonuçlarda ``resultType`` ve
  sunucu kimliği, zorunlu ``MCP-Protocol-Version`` / ``Mcp-Method`` /
  ``Mcp-Name`` başlıklarının gövdeyle doğrulanması, desteklenmeyen sürümde
  ``supported`` listesiyle ``-32022`` hatası, bilinmeyen metotta ``404``)
  hem de ``initialize`` ile açan eski istemcilere (2025-11-25, 2025-06-18,
  2025-03-26; istenen sürüm geri bildirilir) hizmet verir. Modern mesaj
  içeren toplu (batch) istekler reddedilir.
- Ayarlar artık Ayarlar sayfasında modülün ikonuyla kendi **BigMCP** başlığı
  altında (yalnızca **MCP Admin** görür); ``base_setup`` bağımlılığı kalktı.
  İki yeni ayar:

  - **MCP Cache Duration (minutes)** — modern istemcilerin araç listesini ve
    sunucu talimatlarını (genel notlar) yeniden sormadan kullanabileceği
    süre; varsayılan 10 dakika.
  - **MCP Allowed Origins** — tarayıcıdan gelen isteklerde kabul edilen
    siteler. Varsayılan ``*`` (hepsi); virgülle ayrılmış liste girilirse
    yalnızca listedekiler ve Odoo'nun kendi adresi kabul edilir, diğerleri
    ``403`` alır. Sunucudan sunucuya bağlantılar etkilenmez.
- MCP el sıkışmasında bildirilen sunucu sürümü artık manifestten okunur.
- Son kullanıcı için adım adım kurulum kılavuzu (``README.rst``): kurulum,
  yetki ve API anahtarı, istemci bağlantısı, ayarlar, MCP notları örneklerle,
  güvenlik ve sorun giderme.
- Modül ikonu eklendi; ``LICENSE`` dosyası manifestle uyumlu olarak LGPL-3
  metnine çevrildi; ``.gitignore`` artık ``*.pot`` dosyalarını dışlamıyor.

19.0.1.0.2 (2026-10-02)
=======================

- ``call_method`` artık çağıran kullanıcının bağlamını (dil, saat dilimi, seçili
  şirketler) korur. Önceden çağrıya bir ``context`` verildiğinde — okuma
  metotlarında ise her zaman — bu bağlam tümüyle eziliyor, sonuçlar kullanıcının
  dili ve şirketleri yerine varsayılanlarla dönüyordu. Çağrıda verilen
  ``context`` anahtarları yine önceliklidir.

19.0.1.0.1 (2026-10-02)
=======================

- **Ayarlar > Genel Ayarlar > Entegrasyonlar** bölümüne **MCP Result Limit
  (tokens)** ayarı eklendi: tek bir araç çağrısının asistana döndürebileceği en
  büyük sonuç (varsayılan 25.000 token, 1 token ≈ 3 karakter). Sınırı aşan
  sonuç kesilir ve asistana isteği nasıl daraltacağı (daha az alan / daha az
  kayıt) bildirilir. Modül artık ``base_setup``'a bağımlıdır.
- ``search_read`` artık ``{total, records}`` döndürür: ``total`` domain'e uyan
  tüm kayıtların sayısıdır, böylece asistan ``limit`` ile kesilmiş bir sayfayı
  tam sonuçtan ayırt eder. Yeni ``context`` parametresi ile dil seçilebilir ya
  da ``{'active_test': false}`` ile arşivlenmiş kayıtlar dahil edilebilir.
- ``list_models`` artık kullanıcının okuyabildiği **tüm** modelleri, tanımlayan
  modüle göre gruplayarak döndürür (``{modül: {model: etiket}}``); ``limit``
  parametresi kaldırıldı, yerine ``module`` filtresi geldi.
- ``describe_model`` genel görünümde alanların yardım metinlerini göndermez;
  yeni ``fields`` parametresiyle adı verilen alanlar yardım metniyle birlikte
  açıklanır. Domain'de filtrelenemeyen, sıralanamayan ve gruplanamayan alanlar
  ``searchable=false`` ile işaretlenir. ``web_read``, ``get_views`` gibi her
  modelde bulunan genel metotlar yalnızca ``include_orm_methods`` ile listelenir.
- Binary alanlar okumalarda içerik yerine boyut olarak döner (``search_read``
  ve ``call_method`` ile çağrılan salt-okunur metotlar); base64 içerik için
  context'e ``{'bin_size': false}`` verilir.
- Asistan talimatları güncellendi: sayım, toplam ve sıralamalar için
  ``search_read`` satırlarını toplamak yerine ``search_count`` veya
  ``formatted_read_group`` kullanılması yönlendirilir (``read_group`` yerine).
- Araç sonuçları boşluksuz (kompakt) JSON olarak gönderilir; aynı veri daha az
  token harcar.


19.0.1.0.0 (2026-09-17)
=======================

- İlk yayın: ``POST /mcp`` adresinde durumsuz MCP (Streamable HTTP, JSON-RPC
  2.0) uç noktası; ``list_models``, ``describe_model``, ``describe_method``,
  ``search_read`` ve ``call_method`` araçları; API anahtarıyla (Bearer)
  kimlik doğrulama ve **MCP User** / **MCP Admin** rolleri; asistana genel,
  model ya da metot düzeyinde gösterilen **MCP Notes**.
