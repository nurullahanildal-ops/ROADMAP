---
tur: karar
id: K-0375
kapsam: madde
kaynak: kisi
tarih: 2026-12-07
dugum: eko-git-20
---
# K-0375 Laptop Gitea'ya SSH ile bağlanıp klonladı; yalnız yeni ayar (kullanıcı git, adres 10.77.0.1) çalışan Gitea'ya yüklenmemiş ve bu oturum yönetici değil. Masaüstünde yönetici PowerShell aç, sırayla koş: Stop-Process -Name gitea -Force ; Start-ScheduledTask gitea-baslat ; powershell -ExecutionPolicy Bypass -File C:\Projeler\yol-haritasi\araclar\gitea\dump.ps1 -Kur ; Start-ScheduledTask Gitea-Gunluk-Dump (son ikisi EKO-GIT-19 yedek görevi). Gerisini koşu dener. Yaptın mı?

- Soru: Laptop Gitea'ya SSH ile bağlanıp klonladı; yalnız yeni ayar (kullanıcı git, adres 10.77.0.1) çalışan Gitea'ya yüklenmemiş ve bu oturum yönetici değil. Masaüstünde yönetici PowerShell aç, sırayla koş: Stop-Process -Name gitea -Force ; Start-ScheduledTask gitea-baslat ; powershell -ExecutionPolicy Bypass -File C:\Projeler\yol-haritasi\araclar\gitea\dump.ps1 -Kur ; Start-ScheduledTask Gitea-Gunluk-Dump (son ikisi EKO-GIT-19 yedek görevi). Gerisini koşu dener. Yaptın mı?
- Cevap: Yaptım: yönetici PowerShell'de komutları koştum (panelden, 2026-12-07)
- Seçenekler: Yaptım: yönetici PowerShell'de komutları koştum | Bilgisayarı yeniden başlattım (Gitea ayarı yüklenir, yedek görevi kurulmaz) | Şimdilik kalsın: git@ yerine USER@ ile sürsün

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 1 Ortak Git altyapısı 3 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-20|EKO-GIT-20]]
<!-- /yh:baglar -->
