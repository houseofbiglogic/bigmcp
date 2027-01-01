# Mimari

BigMCP sıradan bir Odoo modülüdür. Odoo'ya tek bir HTTP adresi (`/mcp`) ve Odoo ORM'ini çağıran bir dizi
genel araç ekler. Ayrı bir servis, kuyruk ya da verinizin bir kopyası yoktur.

## Bir isteğin yolu

```text
Claude ──HTTPS──▶ /mcp                     controllers/mcp.py
                    │  API anahtarı → Odoo kullanıcısı, MCP rolü, Origin
                    │  modern ya da eski protokol
                    ▼
                  mcp.server               models/mcp_server.py
                    │  argümanlar aracın şemasına göre denetlenir
                    │  salt okunur rol, kapalı modeller
                    │  araç bir savepoint içinde çalışır
                    ▼
                  Odoo ORM                 kullanıcının erişim hakları ve kayıt kuralları
                    │
                    ▼
                  sonuç: asistan için metin
                         + gömülü ekran için A2UI mesajları
```

- **Adres durum tutmaz.** İki istek arasında hiçbir şey saklanmaz; bu yüzden istediğiniz sayıda Odoo
  worker'ıyla ve yük dengeleyici arkasında çalışır.
- **Her araç çağrısı tek bir Odoo işlemidir.** Araç bir savepoint içinde çalışır: hata verirse yaptığı
  değişiklikler geri alınır ve hata metni asistana sonuç olarak gider.
- **Eş zamanlı değişiklikleri Odoo yeniden dener.** İki işlem aynı kayıtta çakışırsa istek, Odoo'nun
  kendi web istemcisinde olduğu gibi baştan çalıştırılır.

## Her iş akışına ayrı araç değil, genel araçlar

Asistan "satış siparişi oluştur" gibi araçlar yerine, model adını argüman olarak alan az sayıda araç
görür. Gerisini bakarak öğrenir: önce `list_models`, sonra `describe_model`, ardından asıl çağrı. Özel
modüller ve Odoo Studio alanları bu sayede ek kod olmadan çalışır.

Araçlar **veriye ne yaptıklarına** göre ayrılmıştır, çünkü kullanıcı Claude'da izni araç araç verir:
okuma, oluşturma, güncelleme, silme ve iş adımlarının kendi araçları vardır. Bkz.
[Araç başvurusu](tools.md).

Yapıdan okunamayan bilgiler, yani terimleriniz ve kurallarınız [MCP notlarından](notes.md) gelir. Genel
notlar sunucu talimatlarıyla, model ve metot notları `describe_model` ve `describe_method` ile gider.

## Modülün parçaları

| Model ya da klasör | Sorumluluğu |
| --- | --- |
| `controllers/mcp.py` | `/mcp` adresi: protokol sürümleri, başlıklar, hata kodları |
| `controllers/card_preview.py` | Kart düzeninin **Preview** sayfası |
| `mcp.server` | Araç tanımları, argüman denetimi, araçların çalıştırılması, kapalı modeller, talimatlar |
| `mcp.a2ui` | Kayıtları tablo ve karta çevirir (A2UI mesajları) |
| `mcp.form` | Yeni kayıt formları ve karttan düzenleme |
| `mcp.line.form` | Sipariş satırları gibi satırların düzenlenmesi |
| `mcp.wizard` | Kartın içinde açılan Odoo pencereleri; bir kayıtta sunulan butonlar |
| `mcp.summary` | Özet ekranı |
| `mcp.chatter` | Karttaki notlar ve aktiviteler; kaydın değişiklik geçmişi |
| `mcp.card.layout` | Model başına, kartın ne göstereceği |
| `mcp.note`, `mcp.prompt` | Yöneticinin yazdığı notlar ve hazır komutlar |
| `mcp.change.log` | Veri değiştirebilecek çağrıların kaydı |
| `a2ui_app/` | Gömülü ekranın kaynak kodu |
| `static/a2ui/index.html` | Ekranın derlenmiş hali, tek dosya |

`mcp.server`, `mcp.a2ui`, `mcp.line.form`, `mcp.wizard`, `mcp.summary` ve `mcp.chatter` soyut
modellerdir: yalnızca kod taşırlar, tabloları yoktur.

## Bağımlılıklar

| Modül | Ne için kullanılır? |
| --- | --- |
| `api_doc` | Hangi metotların herkese açık olduğu, metodun imzası ve docstring'i |
| `attachment_indexation` | PDF, Office ve OpenDocument dosyalarının metni |

`mail` gerekli değildir. Notlar, aktiviteler ve değişiklik geçmişi yalnızca bunları taşıyan modellerde
görünür. BigMCP dışarıdaki hiçbir servise istek göndermez: Claude Odoo'ya bağlanır, tersi olmaz.
