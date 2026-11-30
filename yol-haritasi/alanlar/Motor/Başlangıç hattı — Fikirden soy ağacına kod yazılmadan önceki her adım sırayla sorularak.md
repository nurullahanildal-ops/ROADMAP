---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (1. parça)

Amaç: Fikirden soy ağacına: kod yazılmadan önceki her adım sırayla sorularak kurulur; plan bitince kod (F-0001)

- [x] **1** Y8b Başlangıç hattı: fikirden soy ağacına, plan bitince kod (F-0001) [id:: mot-bas-1] ^mot-bas-1
  - kaynak:: [[F-0001 Başlangıç hattı fikirden soy ağacına, plan bitince kod]]
  - bulunan:: 1/1
  - [x] **1a** Aşama durumu + kod kapısı: fikir → skill → benzer → indirme → ana dallar → kararlar → alt dallar / maddeler → dosya düzeni → kod; plan bitmeden kod maddesi başlamaz (test) [id:: mot-bas-1a] ^mot-bas-1a
    - kaynak:: [[F-0001 Başlangıç hattı fikirden soy ağacına, plan bitince kod]]
    - kanit:: test 121/121 (yeni tests/test_hat.py 4/4: zincir, plan bitmeden basla/bitti reddi, imleç yalnız hat, dal kapısı); ruff + mypy temiz; CLI kuru deneme geçici kopyada (hat kur 12 aşama); dosya: motor/yolharitasi/hat.py, sira.kod_kapisi, TASARIM §25
    - sade:: Plan bitmeden kod yazılmasın diye proje aşamalarını sırayla izler.
  - [x] **1b** Ön skill kontrolü: kurulu skill taraması + `npx skills find`; aday listesi, kurma kişiye sorulur [id:: mot-bas-1b] [dependsOn:: mot-bas-1k, mot-bey-2] ^mot-bas-1b
    - kaynak:: [[F-0001 Başlangıç hattı fikirden soy ağacına, plan bitince kod]]
    - kanit:: test 141/141 (test_hat.test_skill_tara); ruff + mypy temiz; ölçüm: gerçek makinede 124 kurulu skill tarandı; dosya: motor/yolharitasi/hat.py, skills/yh/reference/hat.md, TASARIM §25; commit yok
    - sade:: Yeni projede işe yarayacak hazır yetenekleri bulur, kurmadan önce sorar.
  - [x] **1c** Benzer yazılım: fikir merdiveni (§21) projenin ana fikrine; kapalı benzerde tersine mühendislik önerisi onaya [id:: mot-bas-1c] ^mot-bas-1c
    - kaynak:: [[F-0001 Başlangıç hattı fikirden soy ağacına, plan bitince kod]]
    - kanit:: test 142/142 (test_hat.test_benzer_fikir_karti; bicim düzeltmesiz kırılır); ruff + mypy temiz; yh dogrula temiz; dosya: motor/yolharitasi/hat.py, bicim.py (hat alanları bilinir), skills/yh/reference/hat.md, TASARIM §25; commit yok
    - sade:: Projenin ana fikrine benzeyen yazılımları arar ve öğrenilecekleri çıkarır.
  - [x] **1d** İndirme listesi: gereken dosya / paket / model sorulur, onayla indirilir, yeri `yh yer` [id:: mot-bas-1d] ^mot-bas-1d
    - kaynak:: [[F-0001 Başlangıç hattı fikirden soy ağacına, plan bitince kod]]
    - kanit:: test 143/143 (test_hat.test_indirme_onayla_iner_yeri_yh_yer: her indirme kişiye [?], onaysız/yer dışı kayıt reddi, sha256 ölçüm, paket kanıtı, liste bitince aşama kapanır); ruff + mypy temiz; yh dogrula temiz; dosya: motor/yolharitasi/hat.py, motor/yolharitasi/dosya.py (katman indirme), skills/yh/reference/hat.md, docs/TASARIM.md; commit yok
    - sade:: Gereken dosya ve paketleri listeler, sen onaylayınca indirir.
  - [x] **1e** Ana dallar: şablona göre öneri (UI/UX-Brandkit, Backend, Altyapı ve dil, …; Claude projeye göre ekler), kişi onayı, alan notları [id:: mot-bas-1e] ^mot-bas-1e
    - kaynak:: [[F-0001 Başlangıç hattı fikirden soy ağacına, plan bitince kod]]
    - kanit:: test 144/144 (test_hat.test_dallar_sablon_onay_alan_notlari: şablon önerisi, yeni kategori, tek soru onayı, değişen liste onayı düşürür, alan notları + kategori ayarı, aşama kapanır); ruff + mypy temiz; CLI kuru deneme geçici projede 5 alan; dosya: motor/yolharitasi/hat.py, motor/yolharitasi/cli.py, sablonlar/yazilim/sablon.toml, skills/yh/reference/hat.md, docs/TASARIM.md; commit yok
    - bulunan:: 1/1
    - sade:: Projeye göre ana başlıkları önerir, sen onaylarsın.
  - [x] **1f** Kararlar önerilerle: dil, altyapı, tasarım dili (brandkit yoksa örnek üretmek için prompt) → `yh karar` [id:: mot-bas-1f] ^mot-bas-1f
    - kaynak:: [[F-0001 Başlangıç hattı fikirden soy ağacına, plan bitince kod]]
    - kanit:: test 145/145 (test_hat.test_kararlar_onerili_soru_brandkit_istemi: şablon konuları, önceki karar CEVAP, SOR + cevap konusu, brandkit izi / istem, gec, cevapsızken kapat reddi, toplu kapanış); ruff + mypy temiz; CLI kuru deneme geçici projede; dosya: motor/yolharitasi/hat.py, motor/yolharitasi/cli.py, motor/yolharitasi/suzgec.py, sablonlar/yazilim/sablon.toml, skills/yh/reference/hat.md, docs/TASARIM.md; commit yok
    - bulunan:: 1/1
    - sade:: Dil, altyapı ve tasarım gibi kararları öneriyle birlikte sorar.
  - [x] **1g** Alt dallar ve maddeler sırayla; `Harita.canvas` soy ağacı + Obsidian kasası açılır [id:: mot-bas-1g] ^mot-bas-1g
    - kaynak:: [[F-0001 Başlangıç hattı fikirden soy ağacına, plan bitince kod]]
    - kanit:: test 150/150 (yeni test_hat.test_maddeler_dal_sirayla_onay_canvas_obsidian: onaylı dallardan sıralı onay maddeleri, sonraki dal öncekinden önce sorulmaz, tek soru [?], red / ağaç değişince onay geçmez, kanıtla kapanış, canvas alt dal seviyesi her üretimde kalır, son dalda aşama biter + Obsidian Harita.canvas açılır); ruff + mypy temiz; CLI kuru deneme geçici projede (dallar → maddeler ac / sor / cevap / kapat --acma, aşama [x]); dosya: motor/yolharitasi/hat.py, cli.py, cizim.py (agac_maddeli), gorunum.py, bicim.py (altdal, imza), tests/test_hat.py, skills/yh/reference/hat.md, docs/TASARIM.md §25; commit yok
    - sade:: Ana başlıkların altını işlere böler ve proje ağacını görsel olarak açar.
  - [x] **1h** Dosya düzeni çekirdeği: klasör iskeleti + CLAUDE.md taslağı (onaylı yazım, §12) [id:: mot-bas-1h] ^mot-bas-1h
    - kaynak:: [[F-0001 Başlangıç hattı fikirden soy ağacına, plan bitince kod]]
    - kanit:: test 152/152 (yeni test_hat 2: test_duzen_klasor_iskeleti_claude_md_onayli_yazim, test_duzen_var_olan_claude_md_ustune_yazilmaz: şablon + projeye özgü klasör, kök dışı/.git/kasa/korunan reddi, taslak §12 içerik + yh bloğu, tek soru [?], taslak düzenlenince onay geçmez, onaysız yazım yok, LF CLAUDE.md, var olan CLAUDE.md'ye yalnız yh bloğu); ruff + mypy temiz; CLI kuru deneme scratchpad projede (5 klasör, CLAUDE.md 13 satır, aşama [x]); dosya: motor/yolharitasi/hat.py, motor/yolharitasi/cli.py, motor/yolharitasi/bicim.py, sablonlar/yazilim/sablon.toml, skills/yh/reference/hat.md, docs/TASARIM.md; commit yok
    - sade:: Proje için klasör düzenini ve kural dosyası taslağını kurar.
  - [-] **1i** Yarım proje modu: keşif (§22) var olanı bulur, yalnız eksik dalları sorar (K-0006) [id:: mot-bas-1i] ^mot-bas-1i
    - kaynak:: [[F-0001 Başlangıç hattı fikirden soy ağacına, plan bitince kod]]
    - iptal:: MOT-BAS-2'ye bölündü (yarım proje sırası, kişi 2026-11-26)
  - [x] **1j** Uçtan uca deneme: boş örnek projede hat baştan sona, kod kapısı testle [id:: mot-bas-1j] ^mot-bas-1j
    - kaynak:: [[F-0001 Başlangıç hattı fikirden soy ağacına, plan bitince kod]]
    - kanit:: test 153/153 (yeni tests/test_uctan_uca.py: boş projede init → 12 aşama yalnız CLI → kod kapısı; 3 hata bulundu ve düzeltildi: hat benzer'in önerdiği fikir: kanıtı reddediliyordu, CLAUDE.md taslağında Amaç yerine kapsam dışı yazılıyordu, kapanış onay:: olmadan bitti ile kapanıp kod kapısını açıyordu; her düzeltme geri alınınca test kırılıyor); ruff + format + mypy temiz; bulunan MOT-BAS-6..9; dosya: tests/test_uctan_uca.py, motor/yolharitasi/kanit.py, motor/yolharitasi/islem.py, motor/yolharitasi/hat.py; commit yok
    - bulunan:: 4/4
    - sade:: Boş bir örnek projede bütün başlangıç adımlarını baştan sona dener.
  - [x] **1k** Amaç ve kapsam: tek cümle amaç, hedef kullanıcı, kapsam dışı (yapılmayacaklar), kilometre taşları + MVP; hattın ilk aşaması [id:: mot-bas-1k] ^mot-bas-1k
    - kanit:: test 123/123 (KilometreTesti 2/2: madde düzeyi kilometre + miras, faz kapısı sirali/serbest); ruff + mypy temiz; ikinci proje ilerleme + dogrula temiz; yeni komut yh kilometre, Harita.kilometre, sira.faz_kapisi; dosya: skills/yh/reference/hat.md
    - sade:: Projenin amacını, kimin için olduğunu ve neyi yapmayacağını netleştirir.
  - [x] **1l** Test stratejisi ve bitti tanımı: test / lint / doğrulama komutları, kanıt biçimi; kod başlamadan iskelet [id:: mot-bas-1l] ^mot-bas-1l
    - kanit:: test 155/155 (yeni test_hat 2: test_test_komutlar_bitti_tanimi_onay_tarif_iskelet, test_test_iskelet_komutlar_gecmeden_kapanmaz_toml_korunur; test_uctan_uca test aşaması artık CLI ile: ekle --sablon + ekle --komut, sor, cevap, uygula, [tarif] 4 komut, iskelet TST-OLC ilk iş); ruff + mypy temiz; yh dogrula 0 hata; mutasyon 4/4 yakalandı (imza, dogrulama, çok satırlı TOML, TOML koruması); dosya: motor/yolharitasi/hat.py, motor/yolharitasi/cli.py, motor/yolharitasi/bicim.py, sablonlar/yazilim/sablon.toml, skills/yh/reference/hat.md, docs/TASARIM.md; commit yok
    - bulunan:: 1/1
    - sade:: İşin ne zaman bitmiş sayılacağını ve nasıl kanıtlanacağını baştan belirler.
  - [x] **1m** Hesaplar, maliyet, gizli bilgi, lisans: API anahtarı, barındırma, ücretli servis, .env düzeni, projenin lisansı (§8 kişiye) [id:: mot-bas-1m] ^mot-bas-1m
    - kanit:: test 157/157 · ruff temiz · mypy temiz · dosya: motor/yolharitasi/hat.py (yh hat hesap: ekle/lisans/sor/uygula), dosya: tests/test_hat.py (2 yeni test), dosya: tests/test_uctan_uca.py (hesap CLI)
    - bulunan:: 1/1
    - sade:: Hesap, maliyet, gizli anahtar ve lisans konularını baştan sorar.
  - [x] **1n** Risk ve deneme: belirsiz teknik kararlar için küçük deneme (spike) maddesi; sonucu karar olur, sonra kod [id:: mot-bas-1n] ^mot-bas-1n
    - kanit:: test 174/174 (yeni test_hat 3: risk deneme kanıtla karar olur + aşama kendiliğinden kapanır, risk yok kişiye red deneme ister, risk yok onayla kapanır; test_uctan_uca risk adımı CLI ekle + sonuc); ruff check temiz; mypy temiz; yh dogrula 0 hata; yeni komut yh hat risk ekle/sonuc/yok/kapat; dosya: motor/yolharitasi/hat.py, dosya: motor/yolharitasi/cli.py, dosya: motor/yolharitasi/bicim.py, dosya: tests/test_hat.py, dosya: tests/test_uctan_uca.py, dosya: skills/yh/reference/hat.md, dosya: docs/TASARIM.md; commit yok
    - sade:: Emin olunmayan teknik konuları küçük bir denemeyle sınar, sonuca göre karar verir.
  - [x] **1o** Plan kapanışı: bütün ağaç gözden geçirilir, yh dogrula + kapsam temiz, kişi onayı; kod kapısını açan madde [id:: mot-bas-1o] ^mot-bas-1o
    - kanit:: test 26/26 (test_hat + test_uctan_uca; yeni test_hat 3: kapanis engel varken sorulmaz, onayla kod kapısı açılır + ağaç değişirse onay geçmez + onaydan sonra bekleyen soru engeller, red değişiklik ister; uçtan uca 12. adım CLI hat kapanis sor/cevap/uygula); tam takım 190/191, tek kırmızı test_kasa_temiz.test_ad_yok başka oturumun K-0031 notu yüzünden (YAY-HER-6); mutasyon 5/5 yakalandı (imza, uygula engeli, dogrula, soru, aşama); ruff check temiz; mypy temiz; yh dogrula 0 hata; yh kapsam boş; yeni komut yh hat kapanis [sor | uygula]; dosya: motor/yolharitasi/hat.py, dosya: motor/yolharitasi/cli.py, dosya: tests/test_hat.py, dosya: tests/test_uctan_uca.py, dosya: skills/yh/reference/hat.md, dosya: docs/TASARIM.md; commit yok
    - bulunan:: 1/1
    - sade:: Planı baştan sona gözden geçirir, onayla kod yazmaya izin verir.
  - [x] **1p** Sonradan gelen ana dal: kod başladıktan sonra yeni dal eklenirse o dal için kısa hat (dal planı bitmeden o dalda kod yok) [id:: mot-bas-1p] [dependsOn:: mot-bas-2h] ^mot-bas-1p
    - sorun:: [[S-0011 yh kos 2 deneme kapanmadı]]
    - kanit:: test test_hat 27/27 + test_uctan_uca 1/1 (yeni: test_sonradan_dal_kisa_hat_bitmeden_kod_yok, test_dal_hatti_kapaninca_hatsiz_dal_beklemez, uçtan uca 13. adım yalnız CLI: yeni alan bekler, kısa hat 3 aşama, dal dışı öneri reddi, kapanış onayıyla yeni dal kod sürer); tam takım 213/215, 2 kırmızı bu maddeyle ilgisiz (test_bekci: Plan yürütücü.md MOT-KOS-22 özel ad; test_devir: son biten MOT-SRG-1c kanıt biçimi); mutasyon 6/6 yakalandı (kapı, kısa hat, dalsız koşulu, dal sınırı, planlı red, iptal dal); ruff + mypy temiz; yh dogrula 0 hata; dosya: motor/yolharitasi/sira.py, motor/yolharitasi/hat.py, motor/yolharitasi/cli.py, tests/test_hat.py, tests/test_uctan_uca.py, skills/yh/reference/hat.md, docs/TASARIM.md; commit yok
    - bulunan:: 1/1
    - sade:: Kod başladıktan sonra eklenen yeni ana başlık için kısa plan yapar.
