---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (3. parça)

Amaç: Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma (F-0003)

- [x] **20** Kesintisiz kos: kişi yokken plan bitene ya da kişi gerekene kadar sürer (F-0005) [id:: mot-kos-20] ^mot-kos-20
  - kaynak:: [[F-0005 Kesintisiz kos bağlam devri sağlam, sürücü kendini]]
  - [x] **20a** Bağlam ölçümü oturuma bağlı: sürücü alt oturumları (YH_KOS_SURUCU=1) baglam.json yazmaz; SessionStart yeni oturumda sıfırlar; MOT-KOS-3'ü kapatır (test) [id:: mot-kos-20a] ^mot-kos-20a
    - kaynak:: [[F-0005 Kesintisiz kos bağlam devri sağlam, sürücü kendini]]
    - kanit:: test 198/198 (test_baglam_canli_olcum_oturuma_bagli, test_esik_sonrasi_ilk_madde_bitince_devret, test_bitis_token_olcer_surucu_yazmaz) · ruff/mypy temiz · dosya: motor/yolharitasi/devir.py, motor/yolharitasi/kanca.py, motor/yolharitasi/katman.py, tests/ornek.py · SessionStart sıfırlama yerine oturum kimliği denetimi
  - [x] **20b** Sürücü kendini tazeler: tur sonunda motor kodu değiştiyse kos sur yeni süreçte yeniden başlar, eski kodla sürmez (test) [id:: mot-kos-20b] ^mot-kos-20b
    - kaynak:: [[F-0005 Kesintisiz kos bağlam devri sağlam, sürücü kendini]]
    - kanit:: kos.kod_izi + _sur tur sonu iz kontrolü: değişirse devret ile yeni süreç (YENİDEN DEVREDİLDİ), eski kodla tur sürülmez; 2 test; 437 test OK, ruff+mypy temiz
  - [x] **20c** Ölü sürücü: devret son kos_devret pid'i yaşamıyorsa kos_sur_bitti yazıp yeniden başlatır, --zorla gerekmez (test) [id:: mot-kos-20c] ^mot-kos-20c
    - kaynak:: [[F-0005 Kesintisiz kos bağlam devri sağlam, sürücü kendini]]
    - kanit:: test 198/198 (test_olu_surucu_zorla_istemez) · dosya: motor/yolharitasi/kos.py (yasiyor, devret canli=) · ruff/mypy temiz
  - [x] **20d** Uyku engeli: kos sur çalışırken Windows sistem uykusu SetThreadExecutionState ile engellenir, bitince bırakılır (test: sahte çağrı) [id:: mot-kos-20d] ^mot-kos-20d
    - kaynak:: [[F-0005 Kesintisiz kos bağlam devri sağlam, sürücü kendini]]
    - kanit:: kos.uyku_engeli: SetThreadExecutionState(CONTINUOUS|SYSTEM_REQUIRED) sur başında, finally'de bırakılır; 2 yeni test (sahte çağrı, hatada bırakma); 439 test OK, ruff+mypy temiz
  - [x] **20e** Telefon bildirimi: kos sur durunca ve soru açılınca ntfy konusuna kısa ileti; konu [kos] ntfy_konu, yoksa sessiz; ağ kişi onayıyla (test: sahte gönderici) [id:: mot-kos-20e] ^mot-kos-20e
    - kaynak:: [[F-0005 Kesintisiz kos bağlam devri sağlam, sürücü kendini]]
    - kanit:: kos.py ntfy_konu/ntfy_gonder/_bildir + sur(bildir=); 3 yeni test (sessiz/durunca/soru/hata), 442 test OK, ruff+mypy temiz; gerçek ağ çağrısı yapılmadı
  - [x] **20f** Hazır madde kalmayınca rapor + dur (K-0033): gece_raporu ilk satırı bekleyen soru sayısı ve ilk soru (test) [id:: mot-kos-20f] ^mot-kos-20f
    - kaynak:: [[F-0005 Kesintisiz kos bağlam devri sağlam, sürücü kendini]]
    - kanit:: gece_raporu ilk satırı 'Bekleyen soru: N · ilk: KOD: soru'; test_sur_gece_raporu genişletildi; 442 test OK, ruff+mypy temiz
  - [x] **20g** Kurulum eski komutu bildirir: kur_kullanici.py kurulu commands/yh*.md depodakinden farklıysa listeler, üstüne yazmaz (test) [id:: mot-kos-20g] ^mot-kos-20g
    - kaynak:: [[F-0005 Kesintisiz kos bağlam devri sağlam, sürücü kendini]]
    - kanit:: kur_kullanici.kur eski commands/yh*.md'yi listeler, ezmez; test_kur_kullanici_eski_komutu_bildirir_ezmez; 443 test OK, ruff+mypy temiz
- [x] **21** Kos canlı durum: durum satırında hangi madde, kim yürütüyor, sürücü canlı mı (F-0008) [id:: mot-kos-21] ^mot-kos-21
  - kaynak:: [[F-0008 Kos canlı durum durum satırında ne çalışıyor]]
  - [x] **21a** Canlı durum dosyası _durum/kos_canli.json: kos sonraki yazar (madde, model, yürütme yeri, başlangıç), kaydet temizler, sur pid ve son aracı yazar; bayatlık denetimi (test) [id:: mot-kos-21a] ^mot-kos-21a
    - kaynak:: [[F-0008 Kos canlı durum durum satırında ne çalışıyor]]
    - kanit:: kos.py: canli_madde/temizle/surucu/arac/bayat + akışlı claude_calistir; test_kos +6 test; unittest 206 OK, ruff temiz, mypy temiz
  - [x] **21b** yh durum-satiri: statusLine için tek satır (kos ▶ madde · alt ajan model · süre · son araç / kos ✖ durdu / yh yüzde · sıradaki); ağ yok, hızlı (test) [id:: mot-kos-21b] ^mot-kos-21b
    - kaynak:: [[F-0008 Kos canlı durum durum satırında ne çalışıyor]]
    - kanit:: kos.py durum_satiri + cli durum-satiri (kos ▶ / ✖ durdu / yüzde+sıradaki); test_kos +1 test; unittest 444 OK, ruff temiz, mypy temiz
  - [x] **21c** Kurulum: kur_kullanici.py statusLine ayarını kişiye sorarak ekler, var olanın üstüne yazmaz (test) [id:: mot-kos-21c] ^mot-kos-21c
    - kaynak:: [[F-0008 Kos canlı durum durum satırında ne çalışıyor]]
    - kanit:: kur_kullanici.kur(sor=...) statusLine'ı yalnız onayla ekler, var olana dokunmaz; yeni test geçti, 445 test OK, ruff+mypy temiz
  - [x] **21d** yh kos durum aynı dosyayı kullanır: sürücü canlı mı, şu anki madde, süre (test) [id:: mot-kos-21d] ^mot-kos-21d
    - kaynak:: [[F-0008 Kos canlı durum durum satırında ne çalışıyor]]
    - kanit:: kos.canli_metni: durum_metni kos_canli.json'u durum_satiriyla aynı okur (sürücü canlı/durdu, madde, süre); test_durum_metni_canli_dosyayi_kullanir; 446 test OK, ruff+mypy temiz
- [x] **22** Çok hesap: limit.json her hesabı ayrı tutar, biri dolunca kos öbür hesapla sürer [id:: mot-kos-22] ^mot-kos-22
  - kabul:: iki hesap (~/.claude, ~/.claude-ikinci) ayrı görünür; biri %99'a gelince kos öbürüyle sürer; ikisi doluysa en erken sıfırlanana kadar bekler; testli
  - [x] **22a** limit.json hesap başına: kayıt claude'a verilen CLAUDE_CONFIG_DIR'e bağlı (yoksa ~/.claude); etiket dizin adı, e-posta yazılmaz; eski düz biçim okunur, varsayılan hesaba taşınır [id:: mot-kos-22a] ^mot-kos-22a
    - kabul:: limit_yaz / limit_oku / limit_doldu hesap anahtarıyla çalışır; bir hesabın değeri öbürünün üstüne yazılmaz; eski biçim testi; testli
    - kanit:: test 216/216; test_kos.test_limit_hesap_basina_ve_eski_bicim (hesap ayrı, üstüne yazmaz, eski biçim .claude'a); ruff + mypy temiz; dosya: motor/yolharitasi/kos.py
  - [x] **22b** [kos] hesaplar ayarı: config dizin listesi; claude_calistir seçili hesabın CLAUDE_CONFIG_DIR'iyle başlatır; ayar yoksa bugünkü gibi tek hesap [id:: mot-kos-22b] [dependsOn:: mot-kos-22a] ^mot-kos-22b
    - kabul:: .yolharitasi.toml [kos] hesaplar = [~/.claude, ~/.claude-ikinci]; dizin ya da .credentials.json yoksa o hesap atlanır ve uyarı yazılır; testli (sahte claude)
    - kanit:: hesap_dizinleri/hesap_sec + claude_calistir env + sur env; test_hesaplar_ayari_claude_o_dizinle_baslar; 217 test OK, ruff+mypy temiz
  - [x] **22c** Otomatik hesap geçişi: seçili hesap limit_esigi'ne gelince dolmamış öbür hesaba geçer (olay kos_hesap_gecis); hepsi doluysa en erken resetsAt'e kadar bekler [id:: mot-kos-22c] [dependsOn:: mot-kos-22b] ^mot-kos-22c
    - kabul:: yarıda kesilen madde [/] kalır ve yeni hesapla ilk o sürer; geçiş devir kartına yazılır; testli
    - kanit:: kos._limit_bekle önce dolmamış hesaba geçer (kos_hesap_gecis + devir kartı 'Hesap' satırı), hepsi doluysa en erken resetsAt'i bekler; hesap_sec dolu hesabı atlar; test_sur_limitte_dolmamis_hesaba_gecer + test_sur_hepsi_doluysa_en_erken_sifirlanani_bekler; 448 test OK, ruff+mypy temiz
  - [x] **22d** Görünür limit: kos durum, devir kartı ve gece raporu her hesabın 5 saat / hafta yüzdesini ve sıfırlanma saatini hesap etiketiyle yazar [id:: mot-kos-22d] [dependsOn:: mot-kos-22a] ^mot-kos-22d
    - kabul:: iki hesap iki satır; okunma zamanı eskiyse (5 saatten eski) 'bayat' yazar; testli
    - kanit:: kos.limit_satirlari: hesap başına satır (5 saat/hafta %, sıfırlanma saati, 5 saatten eski okuma 'bayat'); kos durum, devir kartı (Limit satırı), gece raporu bağlandı; limit_yaz hesap başına okundu korur; test_limit_satirlari_iki_hesap_iki_satir_bayat; 449 test OK, ruff+mypy temiz
