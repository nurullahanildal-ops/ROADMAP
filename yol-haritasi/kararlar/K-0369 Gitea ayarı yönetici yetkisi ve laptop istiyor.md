---
tur: karar
id: K-0369
kapsam: madde
kaynak: kisi
tarih: 2026-12-07
dugum: eko-git-20
---
# K-0369 Gitea ayarı yönetici yetkisi ve laptop istiyor. Yönetici PowerShell'de sırayla: Stop-Process -Name gitea ; powershell -ExecutionPolicy Bypass -File C:\Projeler\yol-haritasi\araclar\gitea\kur.ps1 -Kur ; Start-ScheduledTask -TaskName gitea-baslat. Sonra laptopta: git clone ssh://git@10.77.0.1:2222/<sahip>/<depo>.git . Sonuç ne?

- Soru: Gitea ayarı yönetici yetkisi ve laptop istiyor. Yönetici PowerShell'de sırayla: Stop-Process -Name gitea ; powershell -ExecutionPolicy Bypass -File C:\Projeler\yol-haritasi\araclar\gitea\kur.ps1 -Kur ; Start-ScheduledTask -TaskName gitea-baslat. Sonra laptopta: git clone ssh://git@10.77.0.1:2222/<sahip>/<depo>.git . Sonuç ne?
- Cevap: Uyguladım ama klon hata verdi (hatayı yazacağım) (panelden, 2026-12-07)
- Seçenekler: Uyguladım, laptop'tan klon çalıştı | Uyguladım ama klon hata verdi (hatayı yazacağım) | Laptop yanımda olunca yapacağım, şimdilik atla

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 1 Ortak Git altyapısı 3 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-20|EKO-GIT-20]]
<!-- /yh:baglar -->
