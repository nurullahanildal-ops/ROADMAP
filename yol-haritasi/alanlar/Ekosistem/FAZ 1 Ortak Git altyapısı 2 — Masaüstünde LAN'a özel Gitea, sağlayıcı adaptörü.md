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
  - soru:: Yerel CI için masaüstüne Gitea Actions runner kurulsun mu? Şu an Gitea servisi de kurulu değil (3000 portu kapalı); runner depo kodunu doğrudan bu bilgisayarda çalıştırır; onaylıyor musun?
  - secenek:: Şimdilik kurma, CI GitHub'da kalsın (depo açık, dakika ücretsiz)
  - secenek:: Kur: önce Gitea, sonra act_runner (indirme ve kurulum onaylı)
  - oneri:: Şimdilik kurma, CI GitHub'da kalsın (depo açık, dakika ücretsiz)
  - karar:: K-0340
