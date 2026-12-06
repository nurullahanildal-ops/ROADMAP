---
tur: sorun
id: S-0096
madde: eko-git-6a
sorun_turu: guvenlik
durum: kapali
tarih: 2026-12-07
ciddiyet: orta
kapanis: 2026-12-07
---
# S-0096 Gitea kurulum klasörü izinleri daraltılmıyor, servis LocalSystem

- Madde: [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-6a|EKO-GIT-6a]]
- Belirti: araclar/gitea/kur.ps1: kurulum klasörü C:\ altından miras izin alır; yönetici olmayan işlem gitea.exe'yi değiştirip SYSTEM olarak çalıştırabilir (servis ve günlük dump görevi)
