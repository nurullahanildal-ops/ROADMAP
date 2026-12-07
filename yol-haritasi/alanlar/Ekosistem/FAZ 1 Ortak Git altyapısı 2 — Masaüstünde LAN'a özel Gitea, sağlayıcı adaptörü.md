---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-GIT
kilometre: "[[FAZ 1 Ortak Git altyapısı]]"
---
# FAZ 1 Ortak Git altyapısı (2. parça)

- [ ] **10** Gitea Actions runner: CI yerelde koşsun [id:: eko-git-10] [dependsOn:: eko-git-4d] ^eko-git-10
  - kabul:: Masaüstünde act_runner kurulu (kişi onayıyla); ROADMAP Gitea deposunda .gitea/workflows CI unittest+ruff+mypy koşar, yeşil run kanıtı; GitHub Actions dakika kotasına bağlılık kalmaz (depo yeniden özel olursa da CI sürer). Neden: 2026-12-06 GitHub Actions 2000 dk kotası doldu, depo açık yapıldı (K kaydı)
  - efor:: sonnet-medium
  - oncelik:: P2
  - sade:: Testler GitHub kotasına bağlı kalmasın, kendi bilgisayarımızdaki Gitea'da koşsun
  - soru:: EKO-GIT-10 Testler GitHub kotasına bağlı kalmasın, kendi bilgisayarımızdaki Gitea'da koşsun: bu iş senin onayını istiyor (Bu makinede ne Gitea ne de act_runner kurulu (servis kaydı y). Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır); onaylıyor musun?
  - karar:: K-0347
  - sorun:: S-0100
  - secenek:: Evet, yap: Masaüstünde act_runner kurulu (kişi onayıyla)
  - secenek:: Bekle: önce Bu makinede ne Gitea ne de act_runner kurulu (ser… işini ben yapayım
  - secenek:: Hayır: Testler GitHub kotasına bağlı kalmasın, kendi bil… yapılmasın
  - oneri:: Evet, yap: Masaüstünde act_runner kurulu (kişi onayıyla)
  - oturum:: elle
  - onay:: kişi 2026-12-07: Evet, yap: Masaüstünde act_runner kurulu (kişi onayıyla) (panelden, 2026-12-07) (K-0347)
  - bulunan:: 0/1
- [ ] **12** Gitea PR işlemleri sağlayıcı adaptörüne taşınır [id:: eko-git-12] ^eko-git-12
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/saglayici.py,motor/yolharitasi/ekip_kos.py,tests/test_saglayici.py
  - sade:: Gitea ve GitHub PR kodu tek sağlayıcı dosyasında toplanır
  - bulundu:: eko-git-5b
  - oncelik:: P3
- [ ] **13** Gerçek Gitea'da ref yarışı ve PR denemesi [id:: eko-git-13] ^eko-git-13
  - efor:: sonnet-medium
  - dosyalar:: docs/TASARIM.md
  - sade:: Kurulu Gitea'da iki makineyle sahiplik yarışı ve PR açma denenir
  - bulundu:: eko-git-5b
  - oncelik:: P3
