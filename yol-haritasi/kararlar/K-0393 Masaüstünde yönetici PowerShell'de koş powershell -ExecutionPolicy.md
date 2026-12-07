---
tur: karar
id: K-0393
kapsam: madde
kaynak: kisi
tarih: 2026-12-07
dugum: eko-git-25
uygulandi: 2026-12-07
---
# K-0393 Masaüstünde yönetici PowerShell'de koş: powershell -ExecutionPolicy Bypass -File C:\Projeler\yol-haritasi\araclar\gitea\dump.ps1 -Kur ; sonra Start-ScheduledTask -TaskName Gitea-Gunluk-Dump (Gitea kısa süre kapanıp açılır). C:\VAREZ_BACKUPS\gitea\dump.log'da TAMAM satırı çıktı mı?

- Soru: Masaüstünde yönetici PowerShell'de koş: powershell -ExecutionPolicy Bypass -File C:\Projeler\yol-haritasi\araclar\gitea\dump.ps1 -Kur ; sonra Start-ScheduledTask -TaskName Gitea-Gunluk-Dump (Gitea kısa süre kapanıp açılır). C:\VAREZ_BACKUPS\gitea\dump.log'da TAMAM satırı çıktı mı?
- Cevap: sonra : The term 'sonra' is not recognized as the name of a cmdlet, function, script file, or operable program. Check t he spelling of the name, or if a path was included, verify that the path is correct and try again. At line:1 char:97 + ...  C:\Projeler\yol-haritasi\araclar\gitea\dump.ps1 -Kur ; sonra Start-S ... +                                                             ~~~~~     + CategoryInfo          : ObjectNotFound: (sonra:String) [], CommandNotFoundException     + FullyQualifiedErrorId : CommandNotFoundException (panelden, 2026-12-07)
- Seçenekler: TAMAM satırı çıktı | HATA satırı çıktı (metni yazacağım) | Şimdilik kalsın, yedek alınmasın

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 1 Ortak Git altyapısı 3 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-25|EKO-GIT-25]]
<!-- /yh:baglar -->
