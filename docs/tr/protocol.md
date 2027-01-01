# MCP protokol desteği

BigMCP, [Model Context Protocol](https://modelcontextprotocol.io)'ü Streamable HTTP üzerinden,
`POST /mcp` ile gönderilen JSON-RPC 2.0 mesajlarıyla konuşur. Protokolün iki kuşağı aynı adreste sunulur;
hangisinin kullanılacağını istemci belirler.

## Sürümler

| İstemci | Nasıl bağlanır? |
| --- | --- |
| **2026-07-28** (modern) | El sıkışma yoktur. Her istek sürümünü ve yeteneklerini `params._meta` içinde taşır; `server/discover` sürümleri, yetenekleri ve talimatları verir |
| **2025-11-25**, **2025-06-18**, **2025-03-26** (eski) | `initialize` ile başlar. İstemcinin istediği sürüm geri bildirilir; bilinmeyen sürüme 2025-06-18 ile cevap verilir |

`_meta` alanında protokol sürümü bulunan ya da `MCP-Protocol-Version` başlığı eski sürümlerden biri
olmayan istek moderndir. `_meta` taşımayan `initialize` her zaman eski sayılır.

## Yöntemler

| Yöntem | Modern | Eski |
| --- | :---: | :---: |
| `server/discover` | ✓ | |
| `initialize`, `ping` | | ✓ |
| `tools/list`, `tools/call` | ✓ | ✓ |
| `prompts/list`, `prompts/get` | ✓ | ✓ |
| `resources/list`, `resources/read` | ✓ | ✓ |
| `resources/templates/list` (her zaman boş) | ✓ | ✓ |
| Tek istekte birden fazla mesaj (batch) | | ✓ |

Tek kaynak (resource), [gömülü ekranın](a2ui.md) HTML sayfasıdır. Odoo kayıtları kaynak olarak sunulmaz.

Bildirilen yetenekler: `tools`, `resources`, `prompts` ve MCP Apps uzantısı
`io.modelcontextprotocol/ui`.

**Sunulmayanlar:** OAuth, sunucudan istemciye istekler (sampling, elicitation), bildirimler, abonelikler
ve olay akışı. `GET /mcp` bu yüzden reddedilir.

## Modern bir istek

HTTP başlıkları gövdede yazanı tekrarlamalıdır. Bir ağ geçidi isteği başlığa bakarak yönlendirebilir ya
da sınırlayabilir; başlığı gövdesinden farklı bir istek bu denetimi atlatırdı. BigMCP böyle bir isteği
reddeder.

| Başlık | Neye eşit olmalı? | Hangi isteklerde zorunlu? |
| --- | --- | --- |
| `MCP-Protocol-Version` | `_meta["io.modelcontextprotocol/protocolVersion"]` | hepsinde |
| `Mcp-Method` | `method` | hepsinde |
| `Mcp-Name` | `params.name`; `resources/read` için `params.uri` | `tools/call`, `prompts/get`, `resources/read` |

```bash
curl -X POST https://odoo.sirketiniz.com/mcp \
  -H "Authorization: Bearer BURAYA_API_ANAHTARI" \
  -H "Content-Type: application/json" \
  -H "MCP-Protocol-Version: 2026-07-28" \
  -H "Mcp-Method: tools/call" \
  -H "Mcp-Name: search_read" \
  -d '{
    "jsonrpc": "2.0", "id": 1, "method": "tools/call",
    "params": {
      "name": "search_read",
      "arguments": {"model": "res.partner", "fields": ["name", "city"], "limit": 5},
      "_meta": {
        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {}
      }
    }
  }'
```

Düz ASCII olmayan başlık değeri `=?base64?…?=` biçiminde gönderilir.

## Oturumlar

Sunucuda oturum tutulmaz. Eski protokolde istemci, gömülü ekran çizip çizemediğini yalnızca bir kez,
`initialize` sırasında bildirir. BigMCP bu bilgiyi döndürdüğü `Mcp-Session-Id` değerinin içine yazar
(`ui-…` ya da `plain-…`), istemci de bu kimliği her istekte geri gönderir. Böyle bir kimlik gelmezse
ekran verisi sonuçlara konmaz.

## Önbellek

Modern istemciler, yeniden kullanabilecekleri sonuçlarla birlikte `ttlMs` ve `cacheScope` alır. Süre
[MCP Cache Duration](settings.md#önbellek-süresi) ayarından gelir.

| Sonuç | Kapsam |
| --- | --- |
| Araç listesi, kaynak listesi, ekranın HTML'i | `public` |
| `server/discover`, hazır komut listesi: notlarınızı ve komutlarınızı taşırlar | `private` |

## Hatalar

**Araç çağrısının içindeki** bir yanlışlık (hatalı argüman, eksik yetki, Odoo doğrulama hatası),
`isError: true` ve hata metni taşıyan normal bir sonuçtur. Asistan onu okur ve çağrısını düzeltebilir.
Aşağıdaki hatalar isteğin kendisiyle ilgilidir.

| HTTP | Kod | Anlamı |
| --- | --- | --- |
| 401 | | API anahtarı yok, yanlış ya da süresi dolmuş (cevabı Odoo verir) |
| 403 | -32600 | Kullanıcının MCP rolü yok ya da Origin izinli değil |
| 400 | -32700 | Gövde geçerli JSON değil |
| 400 | -32600 | Geçerli bir JSON-RPC mesajı değil ya da modern protokolde toplu istek |
| 400 | -32602 | Zorunlu bir `_meta` alanı eksik |
| 400 | -32020 | Başlık gövdeyle uyuşmuyor |
| 400 | -32022 | Desteklenmeyen protokol sürümü; desteklenenler `data.supported` içinde |
| 404 | -32601 | Bilinmeyen yöntem |
| 200 | -32602 | Bilinmeyen araç, komut ya da kaynak; bozuk `params` |

Eski protokolde, JSON okunduktan sonra bulunan hatalar HTTP 200 ile döner. Bildirime (`id` taşımayan
mesaj) gövdesiz 202 cevabı verilir.
