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
- [ ] **11a** SKILL.md doğrula ve taslağı temizle [id:: eko-git-11a] [dependsOn:: eko-git-11b] ^eko-git-11a
  - ust:: eko-git-11
  - kabul:: diff taslak↔kurulu boş; yol-haritasi/_durum/skill-taslak/eko-git-SKILL.md silinmiş
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: yol-haritasi/_durum/skill-taslak/eko-git-SKILL.md,.claude/skills/eko-git/SKILL.md
  - sade:: Yeni skill kılavuzunun doğru kurulduğunu doğrula ve artık gerekmeyen taslak dosyasını sil.
- [x] **11b** Kullanıcı skill kopyasını güncelle [id:: eko-git-11b] [dependsOn:: eko-git-11c] ^eko-git-11b
  - ust:: eko-git-11
  - kabul:: yh saglik 'kurulu kopyası güncel değil' uyarısı yok; kur_kullanici.durum() eski listesi boş
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: kur_kullanici.py
  - sade:: Kullanıcının makinesindeki skill kılavuzu kopyasını, güncel sürümle yenile.
  - kanit:: kur_kullanici.py --guncelle: saglik uyarısı yok; dosya: kur_kullanici.py
- [x] **11c** S-0098 kapat [id:: eko-git-11c] ^eko-git-11c
  - ust:: eko-git-11
  - kabul:: yh sorunlar çıktısında S-0098 yok; eko-git skill sağlıkta eşik aşmıyor
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: kur_kullanici.py
  - sade:: Skill kılavuzu güncellendi ve sorun çözüldü; uyarının kapalı olduğunu işaretle.
  - kanit:: kur_kullanici.py --guncelle: 1 güncellendi (kos.md); dosya: kur_kullanici.py
