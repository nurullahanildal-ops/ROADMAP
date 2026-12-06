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
