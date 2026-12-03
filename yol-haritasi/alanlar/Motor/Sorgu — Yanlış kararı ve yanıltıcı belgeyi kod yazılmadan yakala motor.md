---
tur: alan
kategori: "[[Motor]]"
kod: MOT-SRG
---
# Sorgu

Amaç: Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala: motor taraması, anlam incelemesi, düzeltme, tetikleme (F-0009)

- [x] **1** yh-sorgula: yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala; mekanik düzelt, anlamı kişiye sor (F-0009) [id:: mot-srg-1] ^mot-srg-1
  - kaynak:: [[F-0009 yh-sorgula yanlış kararı kod yazılmadan yakala]]
  - bulunan:: 2/2
  - [x] **1a** Komut yüzeyi: yh sorgula tara|paket|bulgu|uygula|durum, commands/yh-sorgula.md, reference/sorgula.md, TASARIM §27 [id:: mot-srg-1a] ^mot-srg-1a
    - kaynak:: [[F-0009 yh-sorgula yanlış kararı kod yazılmadan yakala]]
    - kanit:: sorgu.py + cli 'yh sorgula tara|paket|bulgu|uygula|durum' (tara/uygula 1b/1e'ye kadar 'henüz yok'), commands/yh-sorgula.md, reference/sorgula.md, TASARIM §27; tests/test_sorgu.py 4/4; tam takım 455 OK; ruff+mypy temiz
    - sade:: Plandaki yanlış kararları ve boşlukları yakalayan sorgu komutlarını sunar.
  - [x] **1b** Motor taraması: A–I geçişleri, önem, en çok 50 bulgu, _durum/sorgu.json + sorgu olayı (test) [id:: mot-srg-1b] ^mot-srg-1b
    - kaynak:: [[F-0009 yh-sorgula yanlış kararı kod yazılmadan yakala]]
    - kanit:: sorgu_tara.py: 9 geçiş A–I, önem sıralı, en çok 50 bulgu + taşan, _durum/sorgu.json (ajan bulguları korunur) + sorgu olayı; yh sorgula tara bağlı; tests/test_sorgu_tara.py 10/10; tam takım 465 OK; ruff+mypy temiz; gerçek depoda 12 bulgu
    - sade:: Haritayı tarar, önem sırasıyla en çok elli bulgu çıkarır.
  - [x] **1c** Anlam paketi + mercekler: yük taşıyan seçim ≤ 4 KB; amaç uyumu, ön-ölüm, varsayım saldırısı; alt ajan; kanıtsız bulgu düşer [id:: mot-srg-1c] ^mot-srg-1c
    - kaynak:: [[F-0009 yh-sorgula yanlış kararı kod yazılmadan yakala]]
    - kanit:: sorgu_paket.py: yuk_tasiyan 8, paket<=4096 bayt, 3 mercek, ajan_istemi, kanıtsız bulgu düşer, sıfırda 1 kez yeniden bak; tests/test_sorgu_paket.py 7/7; ruff+mypy temiz; tam takımda tek hata test_devir.test_kendi_haritasi, değişiklikten önce de var
    - sade:: Amaca uyumu ve olası çöküşü sınayan kısa bir özet hazırlar.
  - [x] **1d** Yarım proje modu: 2d sonrası sorgu MOT-BAS-10'un 3 sorusunu çalıştırır; 2e ondan sonra [id:: mot-srg-1d] ^mot-srg-1d
    - kaynak:: [[F-0009 yh-sorgula yanlış kararı kod yazılmadan yakala]]
    - kanit:: sorgu_yarim.py: 'yh sorgula yarim' 2d ağacından (yarim_agac olayı) sonra mimari+backend+yapı sorularını çalıştırır, bulgular mercek yarim, kanıtsız düşer, yeniden koşu yarım bulguları yeniler, ağaç yoksa çalışmaz; tests/test_sorgu_yarim.py 4/4; tam takım 469 OK; ruff+mypy temiz
    - sade:: Yarım projede sorgu, denetim sorularını ilk sırada çalıştırır.
  - [x] **1e** Düzeltme: mekanik yama; anlam en çok 5 soru (Etki × Belirsizlik, önerili); yerine:: karar; bulundu:: madde; kisi:: karar (test) [id:: mot-srg-1e] ^mot-srg-1e
    - kaynak:: [[F-0009 yh-sorgula yanlış kararı kod yazılmadan yakala]]
    - kanit:: sorgu_uygula.py: G mekanik yama (bozuk bağ silinir), anlam en çok 5 soru Etki×Belirsizlik önerili, --cevap kisi kararı (yerine) + bulundu:: madde, cevapsız karar yazmaz; tests/test_sorgu_uygula.py 8/8; tam takım 477 OK; ruff+mypy temiz
    - sade:: Bulguları düzeltir, anlam gerektirenler için en çok beş soru sorar.
  - [x] **1f** Tetikleme: hat sorgu aşaması + kapanış engeli; eşik / kilometre açılış önerisi (kanca); KRİTİK bulguda kos DUR (test) [id:: mot-srg-1f] ^mot-srg-1f
    - kaynak:: [[F-0009 yh-sorgula yanlış kararı kod yazılmadan yakala]]
    - kanit:: hat sorgu aşaması (sablon + hat.sorgu_listesi + bosluk._sorgu), kapanış engeli, kanca eşik/kilometre önerisi (sorgu.oneri), kos DUR KRİTİK; tests/test_sorgu_tetik.py 7/7; tam takım 484 OK; ruff+mypy temiz
    - sade:: Sorgu doğru zamanda kendiliğinden önerilir, ağır bulguda gece koşusu durur.
    - bulunan:: 1/1
  - [x] **1g** Skill algısı: SKILL.md kural + açıklama, niyet_bul sorgu niyeti (test) [id:: mot-srg-1g] ^mot-srg-1g
    - kaynak:: [[F-0009 yh-sorgula yanlış kararı kod yazılmadan yakala]]
    - kanit:: test 485/485 OK; ruff + mypy temiz; niyet_bul sorgula niyeti (test_serbest_metin_eslemesi, test_sorgula_niyeti); SKILL.md kural 10 + açıklama + niyet listesi
    - sade:: Kişi sorguyu isteyince yetenek bunu kendiliğinden anlar.
  - [x] **1h** Uçtan uca: yanlış karar ekili örnek harita → bulgu, soru, yerine geçen karar, madde (test_uctan_uca); bu depoda kuru koşu, sonuç kişiye [id:: mot-srg-1h] ^mot-srg-1h
    - kaynak:: [[F-0009 yh-sorgula yanlış kararı kod yazılmadan yakala]]
    - kanit:: tests/test_uctan_uca.py: yanlış karar → B bulgusu → soru (önerili) → yerine geçen karar + bulundu:: madde; 484 test OK, ruff ve mypy temiz. Bu depoda kuru koşu yapılmadı (tara _durum/sorgu.json yazar)
    - sade:: Yanlış kararlı örnek haritada bütün sorgu akışını baştan sona dener.
- [x] **2** Sorgu paketi bayat bulgu taşımasın: kanıt dosyası artık yoksa eski kayıt pakete girmez (ya da yeni yola bağlanır) [id:: mot-srg-2] ^mot-srg-2
  - kabul:: sorgu.json'da kanıt dosyası olmayan kayıt paket_metni çıktısında yok; birim testi
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/sorgu_paket.py
  - sade:: Denetçiye silinmiş dosyalara dayanan eski bulgular gitmesin.
  - bulundu:: mot-srg-1
  - kanit:: test 1498/1498 OK (tam takım); dosya: motor/yolharitasi/sorgu_paket.py kanit_dosyasi_var süzgeci paket()'te; dosya: tests/test_sorgu_paket.py test_kanit_dosyasi_olmayan_bayat_bulgu_pakete_girmez; ruff + mypy temiz
- [x] **3** Sorgu cevabından açılan karar adı bozulmasın: özetteki K-xxxx / madde kimliği silinip 'in '…' gibi kırık ad çıkmasın [id:: mot-srg-3] ^mot-srg-3
  - kabul:: özeti K-0071 ile başlayan bulgudan açılan karar adı kimliği korur ya da düzgün cümle olur; birim testi
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/sorgu_uygula.py
  - sade:: Sorudan kaydedilen kararın adı yarım ve anlamsız çıkmasın.
  - bulundu:: mot-srg-1
  - kanit:: test 1500/1500 OK; test_sorgu_uygula 11/11 (yeni: test_karar_adi_kirik_ek_birakmaz, test_karar_sorusu_ekleri); ruff temiz; mypy temiz; dosya: motor/yolharitasi/sorgu_uygula.py
- [?] **17** Çözüm: Skill önerisi: «mot-srg» iş türü tekrarlıyor [id:: mot-srg-17] ^mot-srg-17
  - oncelik:: P2
  - sorun:: S-0064
  - soru:: «mot-srg» iş türünde 5 iş skill'siz bitti. Bu tür için skill üretilsin mi?
  - secenek:: Üret: skill-creator ile bu iş türü için proje skill'i kur
  - secenek:: Gerek yok, skill'siz sürsün
  - secenek:: Sonra sor
  - oneri:: Üret: skill-creator ile bu iş türü için proje skill'i kur
