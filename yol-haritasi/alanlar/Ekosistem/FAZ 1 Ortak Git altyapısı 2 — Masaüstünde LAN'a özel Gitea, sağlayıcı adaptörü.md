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
  - soru:: Kurulumu onayladın ama koşu işçisi yapamıyor (indirme yasak, yönetici yetkisi yok, kur.ps1'de Gitea SHA256 boş). Gitea ve act_runner nasıl kurulsun?
  - karar:: K-0346
  - secenek:: Yönetici PowerShell'de ayrı bir Claude oturumu açarım, kurulumu birlikte yaparız
  - secenek:: Gitea ve act_runner'ı kendim kurarım, bitince haber veririm
  - secenek:: Vazgeç: CI GitHub'da kalsın
  - oneri:: Yönetici PowerShell'de ayrı bir Claude oturumu açarım, kurulumu birlikte yaparız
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
