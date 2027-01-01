# Sorun giderme

| Belirti | Çözüm |
| --- | --- |
| `401 Invalid apikey` | Anahtar yanlış, silinmiş ya da süresi dolmuş. Yeni anahtar üretin. Başlığın `Bearer` + boşluk + anahtar biçiminde olduğundan emin olun. |
| `401 User not authenticated` | İstek hiç Authorization başlığı taşımıyor. İstemci ayarındaki başlığı kontrol edin. |
| `403 User has no MCP role` | Kullanıcıya bir MCP rolü verin (bkz. [MCP rolleri](roles.md)). |
| `403 Origin not allowed` | İstek bir tarayıcıdan geliyor ve sitesi izinli değil. Adresi **MCP Allowed Origins** ayarına ekleyin (bkz. [İzinli kaynaklar](settings.md#izinli-kaynaklar)). |
| `400 Unsupported protocol version` | İstemci BigMCP'nin bilmediği bir MCP sürümü istiyor. Cevaptaki `supported` listesi desteklenenleri gösterir; istemciyi güncelleyin. |
| `400 Header mismatch` | İstemci modern sürümün zorunlu başlıklarını eksik ya da hatalı gönderiyor; istemci tarafı sorunudur. |
| `404 Method not found` | Modern istemci, BigMCP'nin sunmadığı bir işlev istedi (ör. abonelik). Araçlar, hazır komutlar ve gömülü ekranlar desteklenir. |
| "Your MCP access is read-only" | Kullanıcı **MCP Read-only** rolünde. Veri değiştirebilmesi gerekiyorsa **MCP User** verin. |
| "…closed to MCP clients" | Model **MCP Blocked Models** listesinde (bkz. [Kapalı modeller](settings.md#kapalı-modeller)). |
| Claude sunucuya ulaşamıyor | Bağlayıcı için adres internete 443 numaralı porttan açık olmalıdır (bkz. [Asistanı bağlama](connect.md)). |
| Kayıtlar tablo ya da kart yerine metin olarak geliyor | İstemci gömülü ekranları desteklemiyor (ör. Claude Code) ya da bağlantı son güncellemeden önce kurulmuş: yeniden bağlanıp yeni bir sohbet açın. |
| Kartta bir buton görünmüyor | Kart düzeninde yok, **Visible On** koşulu o kaydı kapsamıyor ya da kullanıcı salt okunur rolde (bkz. [Kart düzenleri](card_layouts.md)). |
| Kartta **Edit** yok | Kullanıcı kaydı Odoo'da değiştiremiyor ya da karttaki alanların hiçbiri o anda değiştirilebilir değil. |
| "This window was already used" ya da "has expired" | Yeni bir pencere açmak için karttaki butona yeniden basın. |
| Asistan bir dosyayı okuyamıyor | Dosya taranmış, resim ya da eski `.doc` / `.xls` biçiminde (bkz. [Dosya okuma](files.md)). |
| Asistan bir modeli bulamıyor | Kullanıcının o modele okuma yetkisi yok, model kapalı (bkz. [Kapalı modeller](settings.md#kapalı-modeller)) ya da asistan yanlış terimle arıyor. Teknik adı söyleyin (ör. faturalar `account.move`) ya da bir genel notla terimi tanımlayın. |
| Asistan şirket kurallarını bilmiyor | İlgili bilgiyi MCP notu olarak yazın (bkz. [MCP notları](notes.md)). |
| Claude Desktop sunucuyu göstermiyor | Yapılandırma dosyasının geçerli JSON olduğundan, Node.js'in kurulu olduğundan ve uygulamanın tamamen kapatılıp açıldığından emin olun. |
