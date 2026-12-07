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
- [x] **12** Gitea PR işlemleri sağlayıcı adaptörüne taşınır [id:: eko-git-12] ^eko-git-12
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/saglayici.py,motor/yolharitasi/ekip_kos.py,tests/test_saglayici.py
  - sade:: Gitea ve GitHub PR kodu tek sağlayıcı dosyasında toplanır
  - bulundu:: eko-git-5b
  - oncelik:: P3
  - kanit:: test 132/132 (paket listesi + saglayici/ekip_kos kullanan testler) · dosya: motor/yolharitasi/saglayici.py · motor/yolharitasi/ekip_kos.py · tests/test_saglayici.py · ruff/mypy temiz · gerçek gh/Gitea sunucusu denenmedi (sahte sunucu ve mock)
  - bulunan:: 2/2
- [/] **13** Gerçek Gitea'da ref yarışı ve PR denemesi [id:: eko-git-13] ^eko-git-13
  - efor:: sonnet-medium
  - dosyalar:: docs/TASARIM.md
  - sade:: Kurulu Gitea'da iki makineyle sahiplik yarışı ve PR açma denenir
  - bulundu:: eko-git-5b
  - oncelik:: P3
  - soru:: Gerçek deneme yapılamadı: bu masaüstünde Gitea servisi kurulu değil, erişim anahtarı (GITEA_TOKEN) ve gitea uzağı da yok. Ayrıca gece koşusunda ağ yasak. Bu iş nasıl ilerlesin?
  - secenek:: Kurulum yardımıyla birlikte elle oturumda yapalım (kurulum onayı o oturumda)
  - secenek:: Gitea'yı, hesabı ve anahtarı ben kuracağım; sonra deneme elle oturumda yapılsın
  - secenek:: Gerçek deneme şimdilik yapılmasın, sahte sunucu testleri yeterli
  - oneri:: Kurulum yardımıyla birlikte elle oturumda yapalım (kurulum onayı o oturumda)
  - karar:: K-0364
- [x] **14** Ekip PR testleri sağlayıcıya göre güncellenir, ekip_kos geçici adları kalkar [id:: eko-git-14] ^eko-git-14
  - efor:: sonnet-medium
  - dosyalar:: tests/test_ekip_kos.py,motor/yolharitasi/ekip_kos.py
  - sade:: Taşıma sonrası eski testler için bırakılan iki geçici bağlantı temizlenir
  - kuyruk:: sonra
  - bulundu:: eko-git-12
  - oncelik:: P3
  - kanit:: test 97/97 tests/test_ekip_al tests/test_ekip_esit tests/test_ekip_kos tests/test_ekip_uzak tests/test_kos_ekip_bekle tests/test_saglayici · dosya: motor/yolharitasi/ekip_kos.py tests/test_ekip_kos.py · geçici adlar (shutil import, _gitea_pr) kalktı · ruff/mypy temiz
- [x] **15** test_saglayici'de hiç koşmayan iki test sınıf içine alınır [id:: eko-git-15] ^eko-git-15
  - efor:: sonnet-medium
  - dosyalar:: tests/test_saglayici.py
  - sade:: Dosya sonuna yanlış girintiyle yazılmış iki test hiç çalışmıyor
  - kuyruk:: sonra
  - bulundu:: eko-git-12
  - oncelik:: P3
  - kanit:: test 32/32 tests/test_saglayici.py (önce 30; YH_KOS_SURUCU açık ve kapalı) · dosya: tests/test_saglayici.py · ruff/mypy temiz
