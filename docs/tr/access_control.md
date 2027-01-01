# Erişim denetimi ve günlükler

Bir çağrının hangi denetimlerden hangi sırayla geçtiği ve nelerin yazıldığı. Yöneticiler için pratik öneriler
[Güvenlik](security.md) sayfasındadır.

## Denetimler

| # | Denetim | Nerede? | Reddedilince |
| --- | --- | --- | --- |
| 1 | API anahtarı geçerli ve bir kullanıcıya ait | Odoo (`auth="bearer"`) | HTTP 401 |
| 2 | Kullanıcının MCP rolü var | `/mcp` adresi | HTTP 403 |
| 3 | Tarayıcı adresi (Origin) izinli | `/mcp` adresi | HTTP 403 |
| 4 | Argümanlar araca uygun | `mcp.server` | araç hatası |
| 5 | Rol değişikliğe izin veriyor | `mcp.server` | araç hatası |
| 6 | Model kapalı değil | `mcp.server` | araç hatası |
| 7 | Erişim hakları, kayıt kuralları, alan grupları | Odoo ORM | araç hatası |

Bütün araçlar anahtarın sahibi olarak çalışır. Kod birkaç yerde, kendi ayarları, kart düzenleri ve değişiklik
geçmişi için daha geniş yetkiyle okur; dışarı verilenler kullanıcının yetkilerine göre süzülür.

## Roller

| Rol | Teknik ad | Kapsadığı |
| --- | --- | --- |
| MCP Read-only | `bigmcp.group_readonly` | |
| MCP User | `bigmcp.group_user` | MCP Read-only |
| MCP Admin | `bigmcp.group_admin` | MCP User |

`base.group_system` (Ayarlar yöneticileri) MCP Admin'i kapsar.

Salt okunur kullanıcı için, yalnızca okuyan araçların çağrıları okuma sayılır. Metotlar ise sabit bir ORM metodu
listesinde bulunuyor ya da `@api.readonly` ile işaretliyse okuma sayılır. Diğer her metot, gerçekte hiçbir şey
değiştirmeyecek olsa bile reddedilir.

## Kapalı modeller

Liste `bigmcp.blocked_models` sistem parametresinde, virgülle ayrılmış teknik adlar olarak saklanır. Başlangıç
listesi:

`ir.config_parameter`, `res.users.apikeys`, `ir.cron`, `ir.rule`, `ir.model.access`,
`ir.actions.server`, `ir.module.module`, `ir.mail_server`, `ir.default`

Kapalı model `list_models` sonucunda yer almaz ve adı verilen her araç onu reddeder. Bilinmesi gereken iki sınır:

- Bağlı bir kaydın **adı**, açık bir modelin alanında yine görünebilir.
- Bir iş metodu, Odoo'da olduğu gibi kapalı bir modeli kendi içinde kullanabilir.

Bilginin kendisi gizli kalmalıysa erişim haklarını kullanın.

## Metotlar

Yalnızca herkese açık metotlar çağrılabilir: adı alt çizgiyle başlayanları Odoo reddeder. Bu yüzden
[kendi modüllerinizdeki metot adları](development.md#kendi-modüllerinizi-asistana-hazırlama) güvenliğinizin bir
parçasıdır.

## Sistem parametreleri

| Parametre | Ayar | Varsayılan |
| --- | --- | --- |
| `bigmcp.cache_ttl_minutes` | MCP Cache Duration | 10 |
| `bigmcp.allowed_origins` | MCP Allowed Origins | `*` |
| `bigmcp.blocked_models` | MCP Blocked Models | yukarıdaki liste |

## Değişiklik kaydı

Veri değiştirebilecek her çağrı, başarılı olsa da hata verse de rol yüzünden reddedilse de `mcp.change.log`
modeline bir satır ekler:

| Alan | İçeriği |
| --- | --- |
| Kullanıcı, tarih | Kim, ne zaman |
| Tool | ör. `update_records` |
| Model, Method | Aracın arkasındaki ORM metodu: bütün silmeler `unlink` olarak görünür |
| Arguments | JSON olarak, gizli değerler maskelenmiş |
| Failed, Result | Hata ya da sonuç metni, en fazla 2.000 karakter |

Satır, aracın savepoint'inin dışında yazılır; başarısız deneme de kayıtta kalır. Kaydı yalnızca kod yazar; hiçbir
rol satırları değiştiremez ya da silemez. Otomatik temizlik yoktur.

Hiçbir şey denenmediği için yazılmayanlar: argümanları araca uymayan çağrılar ve başka bir aracın işi olduğu için
`call_method`'un geri çevirdiği çağrılar.

## Sunucu günlüğü

Her istek ve her araç çağrısı `INFO` seviyesinde bir satır yazar:

```text
MCP request tools/call target=search_read version=2026-07-28 ui=none caller=- origin=- uid=7
MCP tool search_read by uid 7: {'model': 'res.partner', 'limit': 5}
```

| Anahtar | Anlamı |
| --- | --- |
| `ui` | İstemcinin gömülü ekran çizip çizemediği: bildirdiği yetenek, çizemiyorsa `none`, bu istekte belirtmediyse `-` |
| `caller` | Tıklama sohbetteki bir ekrandan geldiyse ve istemci bunu iletiyorsa `view` |

## Maskeleme

Adında `passw`, `secret`, `token` ya da `api_key` geçen argümanların değeri iki kayıtta da `***` olarak yazılır.
**Metodun** adı eşleşiyorsa (ör. `change_password`) bütün argümanları maskelenir.
