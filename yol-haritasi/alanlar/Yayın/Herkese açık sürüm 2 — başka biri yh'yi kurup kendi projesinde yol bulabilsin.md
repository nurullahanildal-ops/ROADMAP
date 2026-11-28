---
tur: alan
kategori: "[[Yayın]]"
kod: YAY-HER
kilometre: "[[v0.1 Özel yetenek reposu]]"
kaynak: "[[00 Proje Tanıtımı]]"
---
# Herkese açık sürüm (2. parça)

Amaç: başka biri yh'yi kurup kendi projesinde yol bulabilsin; herkese açık sürüm (§22.6; Y9).

- [x] **2** ikinci projeyi repodan tamamen çıkar; yh kendi başına Claude skill'i (F-0004) [id:: yay-her-2] ^yay-her-2
  - kaynak:: [[F-0004 İkinci projeyi repodan tamamen çıkar; yh kendi başına Claude skill'i]]
  - [x] **2a** Ürün amacı: 00 Proje Tanıtımı, TASARIM §0 ve README taslağı kişinin amaç cümleleriyle (yeni proje, yarım proje, doğru plan / analiz / soru, dosya düzeni, ana harita, gece ilerleme, ayrıntılı plan + benzer mimari, token tasarrufu, araştırmayla fikir) [id:: yay-her-2a] ^yay-her-2a
    - kaynak:: [[F-0004 İkinci projeyi repodan tamamen çıkar; yh kendi başına Claude skill'i]]
    - onay:: kisi
    - oncelik:: P1
    - kanit:: test test_urun_amaci 2/2 (amaç cümleleri toml [proje] amac = TASARIM §0 = README taslağı = 00 Proje Tanıtımı); takım 178/179 (test_devir kendi_haritasi: önceki YAY-HER-2i kanıt biçimi); ruff+mypy temiz; dogrula 0 hata; dosya: .yolharitasi.toml, docs/TASARIM.md §0, docs/YAYIN-METNI.md, 00 Proje Tanıtımı (yh uret), tests/test_urun_amaci.py
    - bulunan:: 2/2
    - sade:: Ürünün amacı, kişinin cümleleriyle tanıtım belgelerine yazılır.
  - [x] **2b** Pilot belgesi ikinci projeye: docs/PILOT-*.md içeriği ikinci projenin R-109 planına taşınır, buradan silinir (K-0019; ikinci projeye yazma bu karara dayanır) [id:: yay-her-2b] ^yay-her-2b
    - kaynak:: [[F-0004 İkinci projeyi repodan tamamen çıkar; yh kendi başına Claude skill'i]]
    - onay:: kisi
    - oncelik:: P1
    - dosyalar:: docs/PILOT-*.md, ikinci-proje/docs/plans/R-109-yol-haritasi-otomasyonu.md
    - kanit:: PILOT-*.md içeriği (köken, ölçümler, Y5-Y7, kurulum promptu) ikinci projenin R-109 planına taşındı (82 satır, LF); docs/PILOT-*.md silindi
    - sade:: Başka projeye ait deneme belgesi kendi projesine taşınır.
  - [x] **2c** TASARIM'dan ikinci proje: §1, §13, §17, §24 ve öteki proje adı geçişleri genel anlatıma çevrilir; ikinci projeye özgü ölçüm ve adımlar 2b ile ikinci projeye gider [id:: yay-her-2c] ^yay-her-2c
    - kaynak:: [[F-0004 İkinci projeyi repodan tamamen çıkar; yh kendi başına Claude skill'i]]
    - onay:: kisi
    - oncelik:: P1
    - kanit:: test takım 181/181 (kapanış sonrası), ruff+mypy temiz, dogrula 0 hata; docs/TASARIM.md: §1, §13, §17, §24 + toml örneği, devir kartı örneği, Y-tablosu, §21/§22/§23 proje adı geçişleri genel anlatıma çevrildi; grep proje adları, Torvis, PILOT- = 0; LF
    - bulunan:: 1/1
    - sade:: Tasarım belgesinden başka projeye özgü anlatım çıkarılıp genel yazılır.
  - [x] **2d** pilot dalı dalı haritadan çıkar: PIL kategorisi ve PIL-VZ alanı silinir; ikinci projenin kendi haritasında yoksa maddeler oraya taşınır; pil-vz bağımlılıkları temizlenir [id:: yay-her-2d] ^yay-her-2d
    - kaynak:: [[F-0004 İkinci projeyi repodan tamamen çıkar; yh kendi başına Claude skill'i]]
    - onay:: kisi
    - oncelik:: P1
    - dosyalar:: .yolharitasi.toml, yol-haritasi/, ikinci-proje/docs/yol-haritasi/
    - kanit:: test 181/181 OK, ruff + mypy temiz; dogrula 0 hata; silindi: alanlar/Pilot dalı/, kategoriler/Pilot dalı.md, S-0005 (kapatıldı, maddesi kalktı); .yolharitasi.toml PIL kategorisi çıktı; yay-her-1 dependsOn pil-vz-1 kalktı; pil-vz-1/2 bitmişti, pil-vz-3 ikinci projenin haritasında yon-r109-4 (kabul satırı eklendi), ikinci proje dogrula temiz
    - sade:: Başka projeye ait deneme dalı haritadan kaldırılır.
  - [x] **2e** Kasa temizliği: kararlar, dersler, fikirler, Sözlük, devir ve olay günlüğünde proje adı geçişleri genel ada; motor günlüğü yine okur (test); kasa örnek olarak kalır (K-0020) [id:: yay-her-2e] ^yay-her-2e
    - kaynak:: [[F-0004 İkinci projeyi repodan tamamen çıkar; yh kendi başına Claude skill'i]]
    - onay:: kisi
    - oncelik:: P1
    - kanit:: test 184/184 OK (yeni tests/test_kasa_temiz.py: kasada ad 0, olay günlüğü motorla okunur, hafıza bağları çözülür); ruff + mypy temiz; dogrula 0 hata; kararlar, hafiza, fikirler, Sözlük, devir, olaylar.jsonl genel ad; K-0018, K-0019, F-0004, hafıza notu yeniden adlandı, bağlar güncel
    - bulunan:: 1/1
    - sade:: Notlardaki başka proje adları genel ada çevrilir, kayıtlar okunmaya devam eder.
  - [x] **2f** Testler ve ayar: test_cizim, test_ice fixture'ları genel ad; .yolharitasi.toml PIL kategorisi çıkar; YAYIN-METNI temiz [id:: yay-her-2f] ^yay-her-2f
    - kaynak:: [[F-0004 İkinci projeyi repodan tamamen çıkar; yh kendi başına Claude skill'i]]
    - onay:: kisi
    - oncelik:: P1
    - kanit:: test 184/184; ruff + mypy temiz; dosya: tests/test_ice.py
    - sade:: Testlerdeki özel adlar genel adlara çevrilir, ayar dosyası temizlenir.
  - [x] **2g** CLAUDE.md (korunan yol): "İlk pilot …" satırı çıkar, amaç cümlesi girer; kişi onayıyla [id:: yay-her-2g] ^yay-her-2g
    - kaynak:: [[F-0004 İkinci projeyi repodan tamamen çıkar; yh kendi başına Claude skill'i]]
    - soru:: YAY-HER-2g kişi onayı bekliyor (kapı: kişi kategorisi); verilirse maddeye `onay:: kisi` yazılır
    - sorun:: [[S-0006 YAY-HER-2g kişi onayı bekliyor (kapı kişi kategori]]
    - karar:: [[K-0023 Kişi onayı bekliyor — Proje kural belgesinden özel satır kaldırılıp]]
    - kanit:: kişi: 2026-11-26 YAY-HER-2'yi bitir talimatı; dosya: CLAUDE.md (proje adı 0, amaç cümlesi)
    - sade:: Proje kural belgesinden özel satır kaldırılıp amaç cümlesi eklenir.
  - [x] **2h** Bekçi testi: depoda ikinci projenin adı 0 (test); YAY-HER-1c bitince açılır [id:: yay-her-2h] [dependsOn:: yay-her-1c, yay-her-2i] ^yay-her-2h
    - kaynak:: [[F-0004 İkinci projeyi repodan tamamen çıkar; yh kendi başına Claude skill'i]]
    - onay:: kisi
    - oncelik:: P1
    - soru:: Bekçi testi (tests/test_bekci.py) 2 yerde takılıyor: baglayicilar/ikinci-proje/dosya.toml (ikinci proje bağlayıcı örneği) ve tests/test_fikir.py:160 (bilinmeyen motor adı olarak 'ikinci-proje'). Öneri: bağlayıcıyı ikinci projenin deposuna taşı (başka depoya yazma, onayın gerekir), test_fikir'de adı 'bilinmeyen' yap.
    - oneri:: bağlayıcıyı ikinci projenin deposuna taşı + test_fikir adını genel yap
    - karar:: [[K-0029 Bekçi testi (tests test_bekci.py) 2 yerde takılıyor baglayicilar proje]]
    - kanit:: test 187/187 (test_bekci 3/3, test_kasa_temiz OK); ruff + mypy temiz; dogrula 0 hata; bağlayıcı ikinci proje deposuna taşındı (config/yh_baglayici.toml, cmp aynı), baglayicilar/ silindi; kişi: taşı onayı 2026-11-26
    - bulunan:: 1/1
    - sade:: Yayın paketinde başka proje adı kalmadığını bir test sürekli denetler.
  - [x] **2i** ikinci proje adaptörünü motordan çıkar: dosya.py ikinci proje adaptörü ve saglik.py PROJE_TASINACAK ikinci proje tarafında yerel bağlayıcıya; motor genel, ikinci projede /yh çalışır [id:: yay-her-2i] ^yay-her-2i
    - kabul:: motor/ içinde proje adı 0; testler geçer
    - boyut:: M
    - dosyalar:: motor/yolharitasi/dosya.py, motor/yolharitasi/saglik.py, baglayicilar/, tests/, ikinci-proje/
    - onay:: kisi
    - oncelik:: P1
    - kanit:: motor/ içinde proje adı 0 (grep); 164 test OK; ruff+mypy temiz; KomutAdaptor + [uyarla.tasinacak] genel; bağlayıcı örneği baglayicilar/ikinci-proje/dosya.toml
    - sade:: Başka projeye özgü kod ana motordan çıkarılıp o projeye taşınır.
