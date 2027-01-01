# Asistanı bağlama

Asistana üç bilgi verilir:

| Bilgi | Değer |
| --- | --- |
| Sunucu adresi | `https://odoo.sirketiniz.com/mcp` |
| Bağlantı türü | Streamable HTTP (bazı istemciler sadece "HTTP" der) |
| Kimlik doğrulama | `Authorization: Bearer <API anahtarınız>` başlığı |

## claude.ai ve Claude Desktop

Odoo'yu bağlayıcı (connector) olarak ekleyin. Claude, Odoo'ya kendi sunucularından bağlanır; bu
yüzden Odoo'nuz **internetten, HTTPS ile ve 443 numaralı porttan** erişilebilir olmalıdır. Bu,
Claude Desktop için de geçerlidir.

1. Claude'da **Settings > Connectors**'ı açın, **+ Add**'e basıp **Add custom connector**'ı seçin.
2. Sunucu adresini (`https://odoo.sirketiniz.com/mcp`) yazıp devam edin.
3. **Sign-in method** olarak **API key**'i seçin, anahtarınızı yapıştırın ve **Send as** altında
   **Authorization: Bearer**'ı seçin. Ekranınızda bunun yerine **Request headers** görünüyorsa
   `Authorization` başlığını seçip değerine `Bearer BURAYA_API_ANAHTARI` yazın; baştaki `Bearer`
   kelimesi de gereklidir.
4. **Add**'e basın.

Anahtar sonradan değiştirilemez: süresi dolunca bağlayıcıyı kaldırıp yeni anahtarla yeniden ekleyin.

::: warning DİKKAT
Claude'un **Team ve Enterprise** planlarında bağlayıcıyı kurum sahibi bütün kurum için ekler ve
**herkes o tek anahtarı kullanır**. Yani bütün çalışanlar aynı Odoo kullanıcısının yetkileriyle ve
onun adıyla işlem yapar. Yalnızca herkesin sahip olabileceği yetkileri taşıyan bir hesap, tercihen
**MCP Read-only** rolüyle kullanın. Herkesin kendi yetkisiyle çalışması gerekiyorsa
[Claude Code](#claude-code) ya da [kendi ağınızdaki Claude Desktop](#kendi-ağınızdaki-odoo-için-claude-desktop)
bölümündeki gibi kendi anahtarlarıyla bağlansınlar.
:::

## Claude Code

Claude Code (terminal) için tek komut yeterlidir:

```bash
claude mcp add --transport http odoo https://odoo.sirketiniz.com/mcp \
    --header "Authorization: Bearer BURAYA_API_ANAHTARI"
```

## Kendi ağınızdaki Odoo için Claude Desktop

Odoo'nuza internetten erişilemiyorsa
`claude_desktop_config.json` dosyasına aşağıdaki bloğu ekleyin (Ayarlar > Geliştirici >
Yapılandırmayı Düzenle). Bu durumda bağlantı bilgisayarınızdan kurulur; bilgisayarda Node.js kurulu
olmalıdır:

```json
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
```

Dosyayı kaydedip Claude Desktop'ı tamamen kapatıp açın. Sohbet ekranındaki araçlar menüsünde `odoo`
adlı bir sunucu görünmelidir.

## Başka MCP istemcileri

Başka bir MCP istemcisi kullanıyorsanız yukarıdaki üç bilgiyi o istemcinin "uzak MCP sunucusu"
ekranına girin. İstemcinin özel bir **Authorization** başlığı gönderebilmesi gerekir; yalnızca OAuth
destekleyen istemciler BigMCP'ye doğrudan bağlanamaz.

## Bağlantıyı test etme

Asistanı kurmadan önce bağlantıyı denemek isterseniz, bir terminalden:

```bash
curl -X POST https://odoo.sirketiniz.com/mcp \
  -H "Authorization: Bearer BURAYA_API_ANAHTARI" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"ping"}'
```

Her şey yolundaysa yanıt `{"jsonrpc": "2.0", "id": 1, "result": {}}` olur. Hata alırsanız
[Sorun giderme](troubleshooting.md) sayfasına bakın.

Asistan tarafında ise ilk deneme için şu sorular uygundur:

- "Odoo'da hangi modüller kurulu, satışla ilgili modelleri listele."
- "En son oluşturulmuş 5 müşteriyi adı ve şehriyle göster."
- "Bu ayın satış siparişlerini göster." (sohbette tablo açılır)
- "Bu ayın satışlarını müşteriye göre özetle."
