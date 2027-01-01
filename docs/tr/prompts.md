# Hazır komutlar

**Hazır komut**, kullanıcının her seferinde yazmak yerine asistanında listeden seçtiği bir istektir,
ör. "Haftalık satış özeti". Siz bir kez iyi yazarsınız, herkes aynı kalitede sonuç alır. Komut
fazladan yetki vermez: asistan işi, komutu çalıştıran kullanıcının yetkileriyle yapar.

Komutları bütün MCP kullanıcıları görür; yalnızca **MCP Admin** rolündekiler düzenler:
**Ayarlar > Teknik > BigMCP > MCP Prompts**.

1. **Title**: kullanıcının gördüğü ad. **Code** bundan üretilir.
2. **Description**: komutun ne yaptığını anlatan tek cümle.
3. **Prompt Text**: asistana gönderilen mesaj. Değer gelecek yere `{{ period }}` gibi bir yer yazın.
4. **Arguments**: metindeki her `{{ … }}` için bir satır; kullanıcıya gösterilecek açıklaması ve
   zorunlu olup olmadığı.

Örnek:

- **Title:** Haftalık satış özeti
- **Prompt Text:** <span v-pre>{{ period }}</span> içinde onaylanan satış siparişlerini özetle: toplam tutar, en
  büyük 5 müşteri ve bir önceki döneme göre değişim.
- **Arguments:** `period` — Dönem, ör. bu hafta ya da geçen ay

Claude Code'da hazır komut bir eğik çizgi komutudur: `/mcp__odoo__haftalik-satis-ozeti`. Buradaki
`odoo`, sunucuya verdiğiniz addır.
