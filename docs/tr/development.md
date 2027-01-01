# Geliştirme ve testler

## Kendi modüllerinizi asistana hazırlama

Özel modeller ek kod olmadan çalışır. Birkaç alışkanlık onların **iyi** ve güvenli çalışmasını sağlar:

- **Herkese açık metotları özenle adlandırın.** Adı alt çizgiyle başlamayan her metodu asistan çağırabilir.
  Yardımcı metotları `_boyle_adlandirin`.
- **Her iş adımına tek ve açık bir metot verin.** `action_approve` gibi; durumu ve yetkiyi kendisi denetlesin.
  Görünümde bir butonu gizlemek hiçbir şeyi korumaz.
- **Docstring yazın.** `describe_method` onları iletir.
- **Okuyan metotları `@api.readonly` ile işaretleyin.** Böylece `call_read_method` ile, salt okunur
  kullanıcılarda da çalışırlar.
- **Ne yapılacağını söyleyen hata mesajları yazın.** Asistan mesajı okur ve çağrısını düzeltir.
- **Butonları formun başlığına koyun.** `record_actions` ve **Add Form Buttons** oraya bakar.

### Modülle birlikte not kurma

Bir modüle ait bilgi onunla birlikte kurulabilir. `depends` listesine `bigmcp` ekleyip `mcp.note` kayıtları
oluşturun:

```xml
<odoo noupdate="1">
    <record id="note_rental_close" model="mcp.note">
        <field name="name">Closing a rental</field>
        <field name="model_id" ref="model_my_rental"/>
        <field name="method">action_close</field>
        <field name="content">Ask for the return date first. Closing creates the invoice.</field>
    </record>
</odoo>
```

`model_id` yoksa not geneldir, `method` yoksa modele aittir. Hazır komutlar (`mcp.prompt`) ve kart düzenleri
(`mcp.card.layout`) da aynı biçimde kurulabilir.

## Yeni araç ekleme

Önce iki kez düşünün: herkese açık bir metot ve bir not çoğunlukla yeterlidir, her araç ise her sohbette yer
kaplar. Gerçekten gerekiyorsa araç `models/mcp_server.py` dosyasına eklenir:

1. Tanımını `TOOLS` listesine ekleyin; açıklaması asistana aracı **ne zaman** kullanacağını söylesin.
   `readOnlyHint` değerini doğru verin: salt okunur rol ve değişiklik kaydı ona dayanır.
2. Aynı argümanlarla `_tool_<ad>` metodunu yazın. Modellere, kapalı modelleri reddeden `self._model(…)` ile
   ulaşın.
3. Araç veri değiştiriyorsa ve `method` argümanı yoksa, değişiklik kaydı için ORM metodunu `TOOL_METHODS`'a
   ekleyin.
4. Ekran aracı `_view_result(text, messages)` döndürür ve `_meta.ui` taşır.
5. Test yazın.

Araç her türlü hatayı fırlatabilir; metni asistana ulaşır. Sonraki adımı söyleyen bir mesajla `UserError`
kullanın.

## Gömülü ekranı değiştirme

Kaynak `a2ui_app/` klasöründe, derlenmiş hali `static/a2ui/index.html` dosyasındadır. Node.js yalnızca derlemek
için gerekir, Odoo sunucusunda gerekmez.

```bash
cd a2ui_app
npm ci
npm run build
```

Derlenen dosyayı kaynakla birlikte commit'leyin. İstemciler sayfayı modül sürümüne göre sakladığı için bir
değişiklik kullanıcılara ancak manifest'teki **yeni bir sürüm numarasıyla** ulaşır.

Sonucu Claude olmadan görmek için bir [kart düzenini](card_layouts.md) açıp **Preview**'a basın. Gerçek sayfayı
gerçek kayıtlarla gösterir; butonlar orada çalışmaz.

## Testleri çalıştırma

Bir test veritabanında:

```bash
odoo -c /etc/odoo/odoo.conf -d test_database -u bigmcp --test-tags /bigmcp --stop-after-init
```

| Dosya | Kapsamı |
| --- | --- |
| `tests/test_mcp.py` | İki protokol kuşağıyla `/mcp` adresi, araçlar, roller, ayarlar, hazır komutlar, önizleme |
| `tests/test_mcp_tools.py` | Oluşturma, değiştirme, silme, iş adımları, geçmiş, salt okunur kullanıcı |
| `tests/test_mcp_screens.py` | Kartlar, düzenleme, formlar, toplu işlem, özet, pencereler, notlar |
| `tests/common.py` | Kullanıcılar ve test görünümleri; sayfanın yerine geçen, tarayıcısız `McpScreen` |

`McpScreen`, A2UI mesajlarını gerçek sayfa gibi işler ve butonların arkasındaki araçları çağırır; ekranlar böylece
sunucuyla birlikte test edilir.

## Bu dokümantasyon

Sayfalar `docs/` klasöründeki Markdown dosyalarıdır: İngilizceleri kökte, Türkçeleri `docs/tr/` içindedir. Site
[VitePress](https://vitepress.dev) ile derlenir.

```bash
cd docs
npm ci
npm run dev
```

Sayfa eklemek için dosyayı iki dilde oluşturun ve `.vitepress/config.mts` içindeki `GROUPS` listesine bir satır
ekleyin. Her sürümde aynı dosyadaki `VERSION` değerini manifest'teki sürümle eşitleyin.
