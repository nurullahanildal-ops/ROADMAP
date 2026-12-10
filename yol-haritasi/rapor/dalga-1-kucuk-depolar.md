# Dalga 1: küçük depolar (EKO-DSK-3b)

Tarih: 2026-12-10. Madde: EKO-DSK-3b. Onay: vekil K-0783 (kişi kuralı, eski yer korunur). Girdi: [mutlak-yol-etkisi.md](mutlak-yol-etkisi.md).

Sıra (§32): manifest → yedek → kopya → hash → git log eşit → çalıştır. Kaynak silinmedi ve değiştirilmedi.

| Depo | Hedef | Dosya | Ağaç sha256 (ilk 12) | git log eşit | Kirli | Çalıştırma |
|---|---|---|---|---|---|---|
| varez-atolye | `C:\VAREZ-SIRKET\02-PROJELER\varez-atolye` | 29 | 98a34931e251 | evet (1 commit) | 0 | yalnız README, çalışan kod yok |
| Quest3-Workspace | `C:\VAREZ-SIRKET\02-PROJELER\Quest3-Workspace` | 1349 | 37837b2fef6a | evet (1 commit) | 0 | `py tools/quest.py --help` 0 ile döndü; test takımı yok |

- Manifest ve yedek: `C:\VAREZ_BACKUPS\tasima\2026-12-10\` (`<ad>.manifest.json`, `<ad>\`).
- Mutlak yol referansı: 0; düzeltilecek yol yok.
- Bundan sonra canlı yer yeni klasör. Eski `C:\Projeler\<ad>` karantinaya ancak kişi onayıyla gider (EKO-DSK-4a).
- Kalan depolar (dalga 3b-2) önce commit + junction sorusu ister: [mutlak-yol-etkisi.md](mutlak-yol-etkisi.md).
