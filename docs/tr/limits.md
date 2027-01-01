# Sınırlar

Sabit sınırlar ekranları okunur, sonuçları küçük tutar. Bunlar ayar değil, koddaki sabitlerdir.

## Okuma

| Ne? | Sınır |
| --- | --- |
| `search_read` | varsayılan 80 kayıt; çağıran daha fazlasını isteyebilir |
| `read_file` | parça başına 50.000 karakter |
| `record_history` | varsayılan 50 değişiklik |
| `list_models` | yok |

## Tablolar ve kartlar

| Ne? | Sınır |
| --- | --- |
| Sayfa başına kayıt | varsayılan 10, en fazla 50 |
| Tek toplu işlemdeki kayıt | 50 |
| Kartta gösterilen satır | 20; kalanların sayısı altta yazar |
| Satırların sütun sayısı | 6 |
| Karttan düzenlenebilen satırlar | en fazla 50 satırlı kayıtlar |
| Karttaki resimler | 256 piksele küçültülür |
| Otomatik düzendeki alanlar | 6; ayrıca resim ve satırlar |

## Formlar ve pencereler

| Ne? | Sınır |
| --- | --- |
| Formla birlikte yüklenen seçenek | 500; fazlası yazdıkça aranır |
| Böyle bir aramanın sonucu | 20 |
| Açık bir Odoo penceresi | 24 saat geçerli |

## Özet ve notlar

| Ne? | Sınır |
| --- | --- |
| Özetteki blok | 6 |
| Bir bloktaki grup | varsayılan 10, en fazla 30; toplam bütün grupları kapsar |
| Bir rakamın arkasındaki kayıtlar | sayfa başına 10 |
| Notlar ekranındaki mesajlar | metni olan son 5 mesaj, her biri 600 karakter |
| Notlar ekranındaki aktiviteler | 10 |

## Desteklenmeyenler

- OAuth ile giriş. İstemci `Authorization` başlığında API anahtarı gönderebilmelidir.
- `read_file` ile taranmış belgeler, resimler ve eski `.doc` ile `.xls` biçimleri.
- Yeni kayıt formunda satırlar ve dosyalar; bunları gerektiren pencereler.
- Odoo'dan asistana bildirim.
- Sohbetteki bir formdan dosya yükleme.
