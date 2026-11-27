---
tur: alan
kategori: "[[Motor]]"
kod: MOT-GOR
efor: sonnet-medium
---
# Bilgi katmanı ve görünüm

Amaç: projeyi baştan sona görmek (§11, §23.1; Y3).

- [x] **1** Y3 Bilgi katmanı + görünüm [id:: mot-gor-1] [dependsOn:: mot-bey-1] ^mot-gor-1
  - kabul:: §16 Y3 kabul sütunu
  - [x] **1a** Katman: profil, belge dizini, sözlük, tarif, ders bağları, oturum maliyeti (karmayla yalnız değişen) [id:: mot-gor-1a] ^mot-gor-1a
    - kabul:: dizinler karmayla yalnız değişeni yeniler (test)
    - kanit:: test 94/94; test_cizim.KatmanTesti (karmayla yalnız değişen)
  - [x] **1b** `nedir` / `nasil` niyetleri [id:: mot-gor-1b] ^mot-gor-1b
    - kanit:: test 94/94; test_cizim.KatmanTesti.test_sozluk_nedir / test_tarif_nasil
  - [x] **1c** `Roadmap.md` içindekiler: çizili / -- / ★ / ▶ + pano (§11.1) [id:: mot-gor-1c] ^mot-gor-1c
    - kabul:: her durum için işaret testi
    - kanit:: test 94/94; test_cizim.RoadmapTesti (her işaret)
  - [x] **1d** `Bitiş.md` gantt + tahmin [id:: mot-gor-1d] ^mot-gor-1d
    - kanit:: test 94/94; test_cizim.DigerGorunumTesti.test_bitis_ve_tanitim
  - [x] **1e** `Harita.canvas` soy ağacı yerleşimi (§11.3) [id:: mot-gor-1e] ^mot-gor-1e
    - kabul:: üst kutu çocuklarının ortasında (test)
    - kanit:: test 94/94; test_cizim.CanvasTesti (üst kutu ortada)
  - [x] **1f** `00 Proje Tanıtımı.md` (≤ 3 KB) + grafik renkleri [id:: mot-gor-1f] ^mot-gor-1f
    - kanit:: test 94/94; test_cizim (tanıtım ≤ 3 KB)
  - [x] **1g** "Nerede kaldık?": Obsidian'ı açma (§11.2) [id:: mot-gor-1g] ^mot-gor-1g
    - kisi:: el
    - kabul:: örnek kasa Obsidian'da açılır (kişinin gözü)
    - kanit:: kişi: ikinci projenin docs kasası Obsidian'da açıldı 2026-11-26 (obsidian.json)
- [x] **2** Soy ağacı grafiği: Obsidian'da grafik görünümü gibi yuvarlak, tıklanır, sürüklenir düğümler; yerleri soy ağacı gibi yukarıdan aşağı [id:: mot-gor-2] ^mot-gor-2
  - kabul:: kendi küçük eklentimiz (yh-agac, bağımlılıksız düz JS, ağdan indirme yok); alt maddeler biter; kişi kasada dener
  - boyut:: L
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/cizim.py,eklenti/yh-agac/main.js,eklenti/yh-agac/manifest.json
  - [x] **2a** Konum dosyası: motor her düğümün soy ağacındaki yerini, rengini ve bağlı notunu bir dosyaya yazar [id:: mot-gor-2a] ^mot-gor-2a
    - kabul:: yh uret _durum/agac.json yazar (düğüm: ad, not yolu, x, y, düzey, renk; çizgiler); yerleşim canvas ile aynı; testli
    - boyut:: S
    - dosyalar:: motor/yolharitasi/cizim.py,tests/test_cizim.py
    - kanit:: test 261/261 (yeni test_agac_json_canvas_ile_ayni_yerlesim); ruff + mypy temiz; yh uret _durum/agac.json yazdı; dosya: motor/yolharitasi/cizim.py, tests/test_cizim.py
  - [x] **2b** Anlaşılır adlar: düğümde kod değil Türkçe ad yazar; ana dal › alt dal › madde, madde adı başlığın iki nokta öncesi [id:: mot-gor-2b] ^mot-gor-2b
    - kabul:: MOT-KOS-10 gibi kod düğümde görünmez, üzerine gelince görünür; başlık 'Gece sürücüsü: …' ise düğümde 'Gece sürücüsü'; testli
    - boyut:: S
    - dosyalar:: motor/yolharitasi/cizim.py,tests/test_cizim.py
    - kanit:: test 262/262 (yeni test_anlasilir_ad_kod_degil); ruff + mypy temiz; canvas maddeleri anlasilir_ad ile yazar, kod agac.json'da; dosya: motor/yolharitasi/cizim.py, tests/test_cizim.py
  - [x] **2c** Grafik ekranı: eklenti dosyayı okuyup yuvarlak düğümleri ve üstten alta çizgileri çizer; yakınlaştırma, kaydırma, durum renkleri [id:: mot-gor-2c] ^mot-gor-2c
    - kabul:: Obsidian'da 'Soy ağacı' görünümü açılır; düğüm boyu alt madde sayısıyla büyür; renkler canvas ile aynı; dosya değişince kendini yeniler
    - boyut:: M
    - dosyalar:: eklenti/yh-agac/main.js,eklenti/yh-agac/manifest.json,eklenti/yh-agac/styles.css
    - kanit:: test 22/22 node sahte-obsidian sınaması (scratchpad agac_sina.js): 'Soy ağacı' görünümü açılır; dosya yok / bozuk JSON mesajı; yarıçap alt sayısıyla büyür; çizgi üstten alta, etiketli kesikli; wheel yakınlaştırır, sürükleme kaydırır; raw/modify olayında yeniden çizer, görünümü korur; boy 0 iken sığdırma onResize'a kalır; renkler Obsidian canvas --canvas-color-1..6 (obsidian.asar'dan okundu). unittest 200/200, ruff + mypy temiz, LF. dosya: eklenti/yh-agac/main.js. Gerçek Obsidian'da açılmadı: agac.json yazıcısı MOT-GOR-2a yok, kişi denemesi MOT-GOR-2f
    - bulunan:: 1/1
  - [x] **2d** Sürükleme ve tıklama: düğüm fareyle taşınır, çizgiler peşinden gelir; tıklayınca not açılır; üzerine gelince komşular vurgulanır; 'Düzenle' düğmesi ağaç yerleşimine döndürür [id:: mot-gor-2d] ^mot-gor-2d
    - kabul:: sürükleme, tıklayınca not açma, vurgu ve düzenle düğmesi çalışır (kişinin gözü)
    - boyut:: M
    - dosyalar:: eklenti/yh-agac/main.js
    - kanit:: main.js: sürükleme (4px eşik, çizgiler peşinden), tıkla not aç, hover komşu vurgu, Düzenle düğmesi ağaç yerleşimine döner. node --check temiz; 262 test OK, ruff+mypy temiz. Obsidian'da görsel doğrulama YAPILMADI: kişinin gözü bekliyor.
  - [x] **2e** Kasaya kurulum: yh-kur eklentiyi projenin Obsidian kasasına koyar, var olan dosyaya dokunmaz; kurulum kişiye sorulur [id:: mot-gor-2e] ^mot-gor-2e
    - kabul:: kur eklenti klasörünü .obsidian/plugins/yh-agac altına kopyalar; ikinci kurulum boş; testli
    - boyut:: S
    - dosyalar:: motor/yolharitasi/kurulum.py,skills/yh-kur/SKILL.md,tests/test_eklenti.py
    - kanit:: test 9/9 (tests.test_eklenti, yeni test_eklenti_kasaya_kurulur_ikinci_bos); ruff, mypy temiz
  - [-] **2f** Deneme: kişi grafiği bu depoda ve ikinci projenin kasasında açıp dener [id:: mot-gor-2f] [dependsOn:: mot-gor-2a, mot-gor-2b, mot-gor-2c, mot-gor-2d, mot-gor-2e, mot-gor-2g] ^mot-gor-2f
    - kabul:: kişi: grafik bu depoda ve bir örnek projede açıldı, sürükleme ve tıklama çalıştı
    - boyut:: S
    - kisi:: el
    - soru:: MOT-GOR-2f kişi onayı bekliyor (kapı: kişi (el)); verilirse maddeye `onay:: kisi` yazılır
    - sorun:: [[S-0001 MOT-GOR-2f kişi onayı bekliyor (kapı kişi (el)); v]]
    - karar:: [[K-0027 MOT-GOR-2f kişi onayı bekliyor (kapı kişi (el)); v]]
    - iptal:: Kişi 2026-11-27: Obsidian haritası beğenilmedi; yh-agac isteğe bağlı kalıyor (K-0071), yeni harita denemesi MOT-HRT-5c (F-0012)
  - [x] **2g** Canlı vurgu: eklenti _durum/kos_canli.json'u izler; çalışan düğüm yanıp söner, biten yeşile döner [id:: mot-gor-2g] [dependsOn:: mot-gor-2c, mot-kos-21a] ^mot-gor-2g
    - kabul:: kos çalışırken sürdüğü madde grafikte vurgulu; bitince renk değişir; dosya yoksa vurgu yok (kişinin gözü + test)
    - boyut:: S
    - dosyalar:: eklenti/yh-agac/main.js
    - kaynak:: [[K-0041 yh-kos çalışırken ne olduğu nereden görünsün]]
    - kanit:: eklenti/yh-agac/main.js: kos_canli.json izlenir (raw/modify/delete + 5sn yoklama), çalışan düğüm yanıp söner, madde kalkınca yeşil, dosya yok/bozuk/bayat vurgu yok; node harness TAMAM (eşleşme, bitiş, bozuk, bayat, dosya yok); 263 test OK, ruff+mypy temiz; gerçek Obsidian'da göz kontrolü kişide
- [x] **3** yh-agac eklentisine kalıcı node sınaması: sahte obsidian + sahte DOM, tests altında; node yoksa atlanır [id:: mot-gor-3] ^mot-gor-3
  - bulundu:: [[Bilgi katmanı ve görünüm#^mot-gor-2c|MOT-GOR-2c]]
  - kanit:: test 383/383; dosya: tests/js/agac_sinama.js (8 node sınaması) + tests/test_eklenti_node.py (node yoksa atlanır)
