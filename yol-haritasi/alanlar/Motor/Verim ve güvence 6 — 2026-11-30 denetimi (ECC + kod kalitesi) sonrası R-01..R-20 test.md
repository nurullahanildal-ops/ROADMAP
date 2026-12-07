---
tur: alan
kategori: "[[Motor]]"
kod: MOT-VRM
efor: sonnet-medium
---
# Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (6. parça)

- [x] **20** Kişiyi bekleme süresi [id:: mot-vrm-20] ^mot-vrm-20
  - kaynak:: [[F-0048 Kişiyi bekleme süresi]]
  - sade:: Kişiye sorulan soruların ne kadar beklediği görünür ve ölçülür.
  - efor:: sonnet-medium
  - [x] **20a** Bekleyen sorulara yaş, cevap süresi ölçümü, test [id:: mot-vrm-20a] ^mot-vrm-20a
    - kaynak:: [[F-0048 Kişiyi bekleme süresi]]
    - sade:: Bekleyen her sorunun kaç gündür beklediği yazılır, cevap süresi ölçülür.
    - efor:: sonnet-medium
    - oncelik:: P3
    - kanit:: yeni soruyas.py (olay günlüğünden soru yaşı + cevap süresi ortancası), beyin.bekleyen_sorular satırına 'bekliyor: N gün' ve başlığa ortanca cevap süresi; tests/test_soru_yas.py 4 test + test_beyin 18 OK; ruff, mypy temiz
  - [x] **20b** Eski soru hatırlatması ve raporda bekleme süresi, test [id:: mot-vrm-20b] ^mot-vrm-20b
    - kaynak:: [[F-0048 Kişiyi bekleme süresi]]
    - sade:: İki günden eski soru açılışta hatırlatılır; raporda toplam bekleme görünür.
    - efor:: sonnet-medium
    - oncelik:: P3
    - kanit:: soruyas.bekleyenler/hatirlatma/toplam_metni; kanca açılışında 2 günden eski soru satırı (bağlam + görünen), kos.rapor_yaz başlığında toplam bekleme + en eski; tests/test_soru_hatirlat_20b.py 5 test + test_soru_yas, test_kanca, test_kos: 216 test OK; ruff ve mypy temiz
- [ ] **21** CI yeşil: takım GitHub koşucularında geçsin [id:: mot-vrm-21] ^mot-vrm-21
  - kabul:: GitHub Actions'ta 4 işin hepsi yeşil (ubuntu+windows × 3.11+3.12); kanıt run linki. 2026-12-06 run 47679257327: ubuntu 15, windows-3.12 24 kırmızı; yerelde (Windows tr, 3.11 cp1252 + 3.12) 3354 OK
  - efor:: sonnet-medium
  - oncelik:: P1
  - sade:: Testler yalnız bizim bilgisayarda değil, GitHub'ın temiz makinelerinde de geçsin
  - [x] **21a** Windows: TEMP kısa yol (RUNNER~1) ↔ uzun yol karşılaştırması [id:: mot-vrm-21a] ^mot-vrm-21a
    - kabul:: test_cizim, test_depo, test_dogrula, test_fikir, test_hat, test_son_skill, test_test_secimi_92 (uzun liste) koşucuda geçer: yollar resolve() ile ya da kısa adı açılmış TEMP ile karşılaştırılır; yerelde TEMP=C:/PROGRA~1 benzeri kısa yolla sınanır
    - efor:: sonnet-medium
    - oncelik:: P1
    - sade:: Aynı klasörün kısa ve uzun adı testte farklı sayılmasın
    - kanit:: test 123/123 OK; tests/test_kisayol_temp_21a.py: 4 test geci, 8.3 kisa yol YH-ORM~1 resolve edilir; dosya: tests/ornek.py
  - [x] **21b** Araç testleri koşucudaki kurulu araçlardan yalıtılsın [id:: mot-vrm-21b] ^mot-vrm-21b
    - kabul:: test_arac, test_arac_zincir, test_proje_yonlendir, test_kanit_commit_19, test_yh_soru_uctan_uca, test_gizlilik(klasör kökü) koşucuda geçer: PATH / kurulu eklenti / ev dizini sahtelenir, gerçek makineye bakılmaz
    - efor:: sonnet-medium
    - oncelik:: P1
    - sade:: Araç testleri makinede ne kurulu olduğuna göre değişmesin
    - kanit:: KasaTesti.setUp + SahteDepoTesti.setUp: Path.home() sahte tmp dizine yönlendirildi; test_arac, test_arac_zincir, test_proje_yonlendir, test_kanit_commit_19, test_yh_soru_uctan_uca, test_gizlilik 71 test OK; tam takım RC=0
  - [ ] **21c** Linux: tam takım alt süreci ve Windows'a bağlı kod [id:: mot-vrm-21c] ^mot-vrm-21c
    - kabul:: ubuntu'da test_tam_takim_agac_122, test_tam_takim_uzak, test_temp_artik_159, test_test_secimi_92 ('tam takım bitmedi'), test_ekip_uzak (WindowsPath NotImplementedError), test_esdongu_71c (madde yok) geçer
    - efor:: sonnet-medium
    - oncelik:: P1
    - sade:: Linux'ta da arka plan test koşusu bitsin, Windows'a özgü kod çökmesin
  - [ ] **21d** Linux: kur_kullanici hesap 'eski' sayımı [id:: mot-vrm-21d] ^mot-vrm-21d
    - kabul:: ubuntu'da test_kur_hesap (2) ve test_kur_yazma_kancasi geçer: kurulumdan hemen sonra '0 eksik, 0 eski' (koşucuda 8 eski çıkıyor; python3 ↔ py yer tutucu ya da satır sonu farkı şüphesi)
    - efor:: sonnet-medium
    - oncelik:: P1
    - sade:: Linux'ta yeni kurulan dosyalar yanlışlıkla eski sayılmasın
- [ ] **22** Tam takım sonucu geç okununca sahte zaman aşımı [id:: mot-vrm-22] ^mot-vrm-22
  - kabul:: tam_takim_denetle: parça süreçleri ölüyse süre aşımı sayılmaz, sonuç günlükten okunur; sure günlük dosyasının son yazılma anından hesaplanır; süreç canlı ve süre aşıldıysa eskisi gibi zaman aşımı; test: ölü pid + eski başlangıç = 'kırık'/'geçti', canlı pid + eski başlangıç = 'zaman aşımı'
  - boyut:: S
  - efor:: sonnet-medium
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/kos.py,tests/test_kos_tam_takim.py
  - sade:: Koşu durup sonra açılınca biten testler yanlışlıkla 'zaman aşımı' görünüyor
