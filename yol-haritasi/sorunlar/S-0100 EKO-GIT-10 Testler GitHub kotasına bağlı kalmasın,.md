---
tur: sorun
id: S-0100
madde: eko-git-10
sorun_turu: karar
durum: kapali
tarih: 2026-12-07
sinif: kapi
kapanis: 2026-12-07
---
# S-0100 EKO-GIT-10 Testler GitHub kotasına bağlı kalmasın, kendi bilgisayarımızdaki Gitea'da koşsun: bu iş senin onayını istiyor (Bu makinede ne Gitea ne de act_runner kurulu (servis kaydı y). Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır)

- Madde: [[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-10|EKO-GIT-10]]
- Belirti: teşhis: kapı · Bu makinede ne Gitea ne de act_runner kurulu (servis kaydı yok, PATH'te de yok), oturumun yönetici yetkisi de yok. Kişi K-0346 kararında kurulumu kendi açacağı yönetici PowerShell oturumunda birlikte yapmayı seçti, ama madde yine gece koşusuna verildi. Ayrıca `araclar/gitea/kur.ps1` içinde `GITEA_SHA256` hâlâ boş ve betikte act_runner kurulum adımı hiç yok. CI dosyası ile 2 testi hazır; eksik olan kurulum ve yeşil run kanıtı. · denemeler: durum: kapanmadı · Gitea ve act_runner kurulu değil; K-0346 gereği yönetici oturumunda birlikte kurulacak | Kısaca: CI dosyası ve testi hazır 

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-10|EKO-GIT-10]], [[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-11a|EKO-GIT-11a]]
<!-- /yh:baglar -->
