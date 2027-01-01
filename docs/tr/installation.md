# Kurulum

## Ön koşullar

- Odoo 19.
- Odoo'nun, asistanın çalıştığı yerden erişilebilir bir adresi (ör. `https://odoo.sirketiniz.com`).
  Claude.ai gibi bulut asistanları için bu adres internetten ulaşılabilir olmalıdır; Claude Desktop
  ya da Claude Code ile kendi ağınızdaki bir Odoo'ya da bağlanabilirsiniz.
- **HTTPS** şiddetle önerilir: API anahtarı her istekte gönderilir.

## Modülü kurma

1. `bigmcp` klasörünü Odoo'nun addons yoluna kopyalayın.
2. Odoo sunucusunu yeniden başlatın.
3. Geliştirici modunu açın (**Ayarlar > Geliştirici Araçlarını Etkinleştir**) ve
   **Uygulamalar > Uygulama Listesini Güncelle**'ye tıklayın.
4. Uygulamalar'da **BigMCP** araması yapıp **Kur**'a basın.

Kurulumla birlikte Odoo ile gelen iki modül de otomatik olarak etkinleşir: `api_doc` (API
dokümantasyonu) ve `attachment_indexation` (dosyaların yazısını okur).

PDF dosyalarının okunabilmesi için `pdfminer.six` Python paketi gerekir. Paket yoksa Odoo sunucu
günlüğüne bir uyarı yazar ve PDF'ler okunamaz; geri kalan her şey çalışır.

## Sonraki adımlar

1. Her kullanıcıya bir [MCP rolü](roles.md) verin.
2. Her kullanıcı kendi [API anahtarını](api_keys.md) üretsin.
3. [Asistanı bağlayın](connect.md) ve ilk sorunuzu sorun.
4. İsteğe bağlı ama önerilir: [MCP notları](notes.md) ile asistana şirketinizin kurallarını öğretin.

## Modülü güncelleme

1. `bigmcp` klasörünü yeni sürümle değiştirin.
2. Odoo sunucusunu yeniden başlatın.
3. Uygulamalar'da BigMCP için **Yükselt**'e basın.
4. Yeni bir sohbet açın. Tablo ve kartlar açılmıyorsa ya da eski ekran geliyorsa bağlayıcıyı yeniden
   bağlayın: istemci önceki sürümün araç listesini tutuyor olabilir.

Her sürümün getirdikleri modülün
[değişiklik listesinde](https://github.com/houseofbiglogic/bigmcp/blob/19.0/CHANGELOG.rst) yazar.
