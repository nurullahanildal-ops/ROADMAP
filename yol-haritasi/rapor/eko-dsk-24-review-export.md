# EKO-DSK-24: inceleme kopyası 90-YEDEKLER altında (2026-12-10)

Karar: K-0849 (vekil cevabı): kopyala, hash doğrula, eski yerin silinmesi ayrıca sorulsun.

| Ne | Yer |
|---|---|
| Eski yer (duruyor, silinmedi) | `C:\VAREZ-SIRKET-REVIEW-EXPORT` |
| Yeni kopya | `C:\VAREZ-SIRKET\90-YEDEKLER\review-export` |
| Yedek | `C:\VAREZ_BACKUPS\eko-dsk-24-review-export` |
| Manifest | `C:\VAREZ_BACKUPS\eko-dsk-24-review-export.manifest.json` |

- 1957 dosya (`.git` dahil), 23 963 196 bayt. Ağaç özeti kaynak, yedek ve hedefte aynı:
  `a261c5dc010aa1feabd880411a2be3a6d40d57c619f918ddc2cdfc1f377cc65f`.
- Kopyada git temiz, `main...origin/main`, HEAD `be9e614`. Bağlantı ve okunamayan yol yok.
- Dosyalarda eski mutlak yola referans bulunmadı.
- Manifest riski: `tests/test_identity_r056.py` sürüm kapısı izi var; yeni yerde kapı koşulmadı, servis durumu sınanmadı.
- `90-YEDEKLER\README.md` güncellendi.

Geri alma: yeni kopya ve yedek kaldırılır; eski yer değişmedi.

## EKO-DSK-30 (2026-12-10)

- Salt okunur karşılaştırma: eski yer ve yeni kopya 1957 dosya, 23 963 196 bayt; `diff -rq` fark vermedi; ikisinde HEAD `be9e614`.
- Eski yer silinmedi. Silme kişi onayını bekliyor (`yh sor`).
- Kişi onayı: K-0859 "Eski kopyayı sil" (panel, 2026-12-10).
- Silmeden önce SHA-256 karşılaştırması: eski, yeni kopya ve yedek 1957 dosya, fark 0, bağlantı 0.
- Silme **yapılmadı**: Claude Code yerleşik güvenlik denetimi komutu reddetti (C kökündeki klasörü yalnız kişi silebilir). Dolanılmadı.
- Kişi için (PowerShell): `Remove-Item -LiteralPath 'C:\VAREZ-SIRKET-REVIEW-EXPORT' -Recurse -Force`
- Sonra: `yh bitti EKO-DSK-30`.
