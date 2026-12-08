---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-KPT
kilometre: "[[FAZ 7 Profesyonel kokpit]]"
---
# FAZ 7 Profesyonel kokpit (2. parça)

- [x] **10** Bilgisayarlar paneline bu makinenin ölçümü ve Git ileri / geri sayısı [id:: eko-kpt-10] ^eko-kpt-10
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/haritaveri.py,harita/kokpit.js,tests/test_kokpit_makineler.py
  - sade:: kendi bilgisayarının ölçümleri ve uzakla commit farkı da panelde görünsün
  - bulundu:: eko-kpt-3a
  - soru:: Yeni maddelerde yer / sıra: EKO-KPT-10 sırasız olabilir: EKO-KPT-3b ile aynı dosya (harita/kokpit.js), aralarında bağ yok (+3 madde daha). Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - karar:: K-0465
  - oncelik:: P3
  - kanit:: test 428/428 (1 atlandı) .yolharitasi/testler/eko-kpt-10.txt · test 43/43 tests/test_kokpit_makineler.py ve ekip/eko testleri · dosya: motor/yolharitasi/haritaveri.py, harita/kokpit.js, tests/test_kokpit_makineler.py · ruff/mypy temiz · VS Code'da canlı denenmedi
- [x] **12** Ekran testi: yol haritası ilk ekranda değil [id:: eko-kpt-12] ^eko-kpt-12
  - efor:: sonnet-medium
  - dosyalar:: harita/kokpit.js,tests/test_harita_ekran.py
  - sade:: Üstteki yeni paneller yol haritasını ilk ekranın altına itiyor
  - bulundu:: eko-kpt-3b
  - soru:: Yeni maddelerde yer / sıra: EKO-KPT-12 sırasız olabilir: EKO-KPT-4b ile aynı dosya (harita/kokpit.js), aralarında bağ yok (+2 madde daha). Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - karar:: K-0469
  - kanit:: test 4/4 tests/test_harita_ekran.py (tarayıcıda koştu, önce 1 hata: metro 1576 > 1000) · test 307/307 ilgili dosyalar · dosya: harita/kokpit.js · ruff/mypy temiz · VS Code'da canlı denenmedi
- [x] **13** Dosya Merkezi: uzak dosya makine etiketiyle [id:: eko-kpt-13] ^eko-kpt-13
  - efor:: sonnet-medium
  - dosyalar:: eklenti/yh-harita/src/dosya/,motor/yolharitasi/haritaveri.py,tests/test_eklenti_dosya.py
  - sade:: Öteki bilgisayardaki dosyalar listede makine adıyla görünsün ve açılsın.
  - bulundu:: eko-kpt-5b
  - oncelik:: P3
  - kanit:: test 231/231 (1 atlandı) tests/test_eklenti_dosya.py + test_vsix + paket listesi; ruff ve mypy temiz; dosya: eklenti/yh-harita/src/dosya/agac.js; dosya: eklenti/yh-harita/src/dosya/index.js; dosya: tests/test_eklenti_dosya.py; ölçüm: bu depoda 22 uzak dosya listelendi; VS Code'da canlı denenmedi; eksik: yalnız ana dala girmemiş yh/<makine> dallarındaki dosyalar görünür, doğrudan main'de çalışan makinenin ve commit'lenmemiş dosyaları görünmez
- [x] **14** Yeni altı sekme panel yerleşiminde sekme olarak gruplansın, yükseklik yetsin [id:: eko-kpt-14] ^eko-kpt-14
  - efor:: sonnet-medium
  - dosyalar:: eklenti/yh-harita/src/panel/dock.js,tests/test_dock_panel.py
  - sade:: Altı yeni bölüm VS Code panelinde alt alta sıkışabilir; yan yana sekme olsunlar
  - kuyruk:: sonra
  - bulundu:: eko-kpt-7a
  - oncelik:: P3
  - kanit:: test 10/10 tests/test_dock_panel.py + test_eklenti_panel + test_altsurec_kodlama; ruff ve mypy temiz; dosya: tests/test_dock_panel.py; istek MOT-HRT-55 (b87f8fe8) ile karşılanmış: altı panel Projeler / İşler ve kararlar / Skills sekmelerinde, akış yerleşiminde içerik yüksekliğiyle, dockview yalnız Pano'da; dock.js değişmedi, test bunu sabitler; VS Code'da canlı denenmedi
- [x] **15** Çıktı kartında katalog yolunu proje ayarına yaz [id:: eko-kpt-15] ^eko-kpt-15
  - efor:: sonnet-medium
  - dosyalar:: .yolharitasi.toml
  - sade:: Ajan çıktıları kartlarda görünsün diye katalog dosyasının yeri proje ayarına eklenir
  - kuyruk:: sonra
  - bulundu:: eko-kpt-6a
  - soru:: Yeni maddelerde yer / sıra: MOT-KOS-122 sırasız olabilir: EKO-KPT-15 ile aynı dosya (.yolharitasi.toml), aralarında bağ yok. Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - soru_makine:: ana
  - karar:: K-0541
  - kanit:: dosya: .yolharitasi.toml · test 1309/1309 (2 atlandı) .yolharitasi/testler/eko-kpt-15.txt + tests.test_eko_json · ölçüm: gerçek katalogdan okuma durumu okundu, 611 ajanlı dosya, listelenen 200/200 diskte var · ruff/mypy temiz · canlı denenmedi (VS Code'da kart gözle bakılmadı)
