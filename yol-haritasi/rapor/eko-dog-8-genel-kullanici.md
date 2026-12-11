# EKO-DOG-8: genel kullanıcı yolu (eko kapalı, temiz kurulum)

Tarih: 2026-12-11 · tek makine, geçici git projesi, ayrı kullanıcı klasörü (HOME / USERPROFILE geçici).

## Yürütülen adımlar

| Adım | Sonuç |
|---|---|
| `yh kur --kesif .` | çıkış 0 |
| `yh kur --kesif --yarim .` | çıkış 0 |
| `yh init` | çıkış 0, 20 yeni dosya / klasör; ayarda `[eko]` tablosu yok |
| `yh hat kur` | çıkış 0, `YON-PLN-1` + 15 aşama |
| `yh hat durum` | çıkış 0, kod kapısı kapalı |
| `yh hat bolum <aşama>` (15 aşama) | çıkış 0 |

Çıktılarda ve projeye yazılan dosyalarda VAREZ, makine adı, gerçek ev yolu, motor deposunun yolu ve `localhost:3000` yok.
Görülen yollar yalnız geçici projenin kendi yolu.

Test: `tests/test_genel_kullanici.py` (`py -3.12 -m unittest tests.test_genel_kullanici`, 1/1).

## Not (hata sayılmadı)

- Seçeneksiz `yh kur` "`--kesif` ver", eylemsiz `yh hat` kullanım satırı verir (çıkış 2); belgelenen yol yukarıdaki adımlar.
- `yh hat skill` amaç kararı yokken `--sorgu` ister (çıkış 2, açıklayıcı ileti).

## Denenmedi

- `/yh-kur` skill'inin kişiyle soru-cevap akışı (yalnız motor komutları koşuldu).
- İkinci makine.
