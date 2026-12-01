---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BEY
---
# Beyin ve devir (2. parça)

Amaç: Sorgulama beyni, devir kartı ve dosya yeri düzeni.

- [x] **6** Hatadan derse otomatik: tekrar eden ret ders olur, paket dersi taşır (F-0013) [id:: mot-bey-6] ^mot-bey-6
  - kaynak:: [[F-0013 Hatadan derse otomatik tekrar eden ret ders olur, paket dersi taşır]]
  - sade:: Aynı hata tekrar edince ders yazılır ve sonraki işe hatırlatılır
  - efor:: sonnet-medium
  - [x] **6a** Kalıp ve sayaç: ret ve sorun nedenleri kalıba indirgenir (sayı, kimlik, yol atılır); 3. tekrarda taslak ders ve olay (test) [id:: mot-bey-6a] ^mot-bey-6a
    - kaynak:: [[F-0013 Hatadan derse otomatik tekrar eden ret ders olur, paket dersi taşır]]
    - sade:: Aynı hatanın kaçıncı kez yaşandığı sayılır, üçüncüde ders açılır
    - efor:: sonnet-medium
    - kanit:: test 593/593
  - [x] **6b** Taslak dersin dolması: yh ve kos turunda taslak ders varsa önce doldurulur; dolmayan taslak işaretli kalır (test) [id:: mot-bey-6b] ^mot-bey-6b
    - kaynak:: [[F-0013 Hatadan derse otomatik tekrar eden ret ders olur, paket dersi taşır]]
    - sade:: Açılan dersin sebebi ve çözümü ilk fırsatta yazılır
    - efor:: sonnet-medium
    - kanit:: test 596/596; ruff ve mypy temiz; kalip.bekleyenler/doldur, yh ders doldur|bekleyen, kos paketi 'önce taslak ders' satırı; dolmayan taslak işaretli kalır (tests/test_kalip.py)
  - [x] **6c** Süreç dersi pakete: dosyaya bağlı olmayan dersler her kos paketinde en çok 2 satır (test) [id:: mot-bey-6c] ^mot-bey-6c
    - kaynak:: [[F-0013 Hatadan derse otomatik tekrar eden ret ders olur, paket dersi taşır]]
    - sade:: Dosyayla ilgili olmayan dersler de her işe hatırlatılır
    - efor:: sonnet-medium
    - kanit:: test 597/597; ruff ve mypy temiz; kalip.surec_dersleri + kos paketinde 'süreç dersi' satırı en çok 2, taslak ve dosyalı ders girmez (tests/test_kalip.py)
  - [x] **6d** Sorun kapanışında ders: dersiz kapanışta uyarı; aynı tür 2. kez kapanıyorsa ders önerisi; engellemez (test) [id:: mot-bey-6d] ^mot-bey-6d
    - kaynak:: [[F-0013 Hatadan derse otomatik tekrar eden ret ders olur, paket dersi taşır]]
    - sade:: Sorun kapanırken ders gerekip gerekmediği sorulur
    - efor:: sonnet-medium
    - kanit:: test: 601 test OK (yeni tests/test_sorun_ders_uyari.py 4 test); ruff temiz; mypy 61 dosya temiz. islem.kapat_uyarili: dersiz kapanışta uyarı, aynı tür 2. kez kapanınca ders önerisi, engellemez
  - [x] **6e** Harita verisi ve geçmiş: tekrar eden kalıplar harita verisine girer; günlükteki 36 ret bir kez taranır, kuru koşu kişiye (test) [id:: mot-bey-6e] [dependsOn:: mot-hrt-1b] ^mot-bey-6e
    - kaynak:: [[F-0013 Hatadan derse otomatik tekrar eden ret ders olur, paket dersi taşır]]
    - sade:: Haritada tekrar eden hatalar sayısıyla görünür, eski hatalar da taranır
    - efor:: sonnet-medium
    - kanit:: test: 632 test OK (yeni tests/test_kalip_tara.py 5 test); ruff ve mypy temiz. kalip.tekrarlar -> haritaveri sorunlar['tekrarlar']; kalip.gecmis_tara + yh ders tara (kuru koşu, --yaz ile açar); gerçek günlükte kuru koşu 0 kalıp
- [x] **7** Süzgeç yanlış CEVAP: ilgisiz karar eşleşmesi (komut haritası yeri sorusuna K-0020 döndü) [id:: mot-bey-7] ^mot-bey-7
  - kabul:: yh sor --kisiye 'Komut haritası haritada nerede dursun?' K-0020'yi cevap saymaz; eşleşme eşiği konu ve anahtar sözcükle sıkılaşır, örnek test
  - boyut:: S
  - efor:: sonnet-medium
  - kaynak:: [[K-0107 Not 3 bağımsız işe bölünsün mü yarım hat zinciri, araç denetimi]]
  - sade:: Soru süzgeci ilgisiz eski kararı cevap diye vermez.
  - kanit:: test: tests/test_suzgec.py 19 test OK (yeni test_tek_ortak_sozcuk_cevap_sayilmaz); yh sor komut haritası sorusu SOR döndü, K-0020 cevap değil; ruff temiz
- [x] **8** Fikir merdiveni derlenmiş liste kaynaklarını kullansın [id:: mot-bey-8] ^mot-bey-8
  - kaynak:: [[F-0036 Fikir merdiveni derlenmiş liste kaynaklarını kullansın]]
  - efor:: sonnet-medium
  - [x] **8a** fikir.md 3. basamak awesome + public-apis, 5. basamak build-your-own-x; dış tarama notunda liste kaynağı (belge) [id:: mot-bey-8a] ^mot-bey-8a
    - kaynak:: [[F-0036 Fikir merdiveni derlenmiş liste kaynaklarını kullansın]]
    - efor:: sonnet-low
    - kanit:: dosya: skills/yh/reference/fikir.md; test 13/13 tests.test_fikir + belge testleri
  - [x] **8b** Liste kaynaklı aday da `yh fikir dogrula` ile GitHub'dan doğrulanır (test) [id:: mot-bey-8b] ^mot-bey-8b
    - kaynak:: [[F-0036 Fikir merdiveni derlenmiş liste kaynaklarını kullansın]]
    - efor:: sonnet-medium
    - kanit:: test tests.test_fikir 14/14 geçti (yeni test_liste_kaynakli_aday_github_den_dogrulanir); ruff temiz; tam takım 1561 testte 1 önceden var olan hata: test_baslatici.test_hooks_json_iki_platform
- [ ] **9** Sıkıştırma sonrası kurtarma izi [id:: mot-bey-9] ^mot-bey-9
  - kaynak:: [[F-0049 Sıkıştırma sonrası kurtarma izi]]
  - sade:: Sohbet kısaltılınca hangi bilginin özetten geri kurulduğu kayda geçer.
  - efor:: sonnet-medium
  - [ ] **9a** Sıkıştırmadan sonraki ilk açılışta kurtarma olayı, test [id:: mot-bey-9a] ^mot-bey-9a
    - kaynak:: [[F-0049 Sıkıştırma sonrası kurtarma izi]]
    - sade:: Sohbet kısaltıldıktan sonraki ilk açılışta bu olay ve süren iş kaydedilir.
    - efor:: sonnet-medium
    - oncelik:: P3
  - [ ] **9b** Devir kartında yeniden kuruldu satırı, test [id:: mot-bey-9b] ^mot-bey-9b
    - kaynak:: [[F-0049 Sıkıştırma sonrası kurtarma izi]]
    - sade:: Oturum sonu kartı bilginin bir kısmının özetten geri kurulduğunu söyler.
    - efor:: sonnet-medium
    - oncelik:: P3
