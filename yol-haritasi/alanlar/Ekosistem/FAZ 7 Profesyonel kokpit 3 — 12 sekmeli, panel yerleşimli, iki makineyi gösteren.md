---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-KPT
kilometre: "[[FAZ 7 Profesyonel kokpit]]"
---
# FAZ 7 Profesyonel kokpit (3. parça)

- [x] **20** Laptop nabız aralığını ölçüme dayalı iyileştir [id:: eko-kpt-20] ^eko-kpt-20
  - kabul:: Aktif çalışmada 30-60 sn aralığı değerlendirilir; git, ağ ve sistem yükü ölçülmeden sabit değiştirilmez; ölçüm kanıtı ve seçilen değerin gerekçesi yazılır; boşta aralık uzun kalır
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/ekip_uzak.py, motor/yolharitasi/operasyon.py, tests/test_ekip_gorunum.py
  - sade:: Laptopun durum bilgisi panelde daha taze görünür; ayar ölçümle seçilir
  - karar:: K-0687
  - oncelik:: P3
  - kanit:: test 59/59 (ekip_uzak, ekip_gorunum, operasyon); ruff + mypy temiz; ölçüm: ayrıntı üretimi 0,25 sn, yük 3,5 KB, uzak ref sorgusu 0,46 sn; aktif koşuda nabız 50 sn (tur 60 sn, 60 titreşimle her ikinci turu atlatırdı), boşta 600 sn; dosya: motor/yolharitasi/ekip_uzak.py, tests/test_ekip_gorunum.py
- [-] **21** Ajanın son terminal çıktısını yuva kaydına yaz (panel okumaya hazır) [id:: eko-kpt-21] ^eko-kpt-21
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/kos.py, motor/yolharitasi/yuva.py, tests/test_ajan_cikti.py
  - sade:: Panel çıktıyı gösterebiliyor ama koşu çıktıyı henüz kaydetmiyor; kaydı eklenecek.
  - bulundu:: eko-kpt-17
  - karar:: K-0710
  - oncelik:: P3
  - iptal:: EKO-KPT-17b ile aynı iş (kos.py, yuva.py); 17b kalır (kişi, sorgu K-0767)
  - bulunan:: 0/1
- [x] **17a** Gizli değer maskesi ve ajan özetinde son N satır (motor) [id:: eko-kpt-17a] ^eko-kpt-17a
  - ust:: eko-kpt-17
  - kabul:: Token / anahtar / şifre / Bearer / URL parolası / özel anahtar desenleri [gizli] olur, sıradan metin değişmez; ajan özetinde son N dolu satır maskeli, kayıt yoksa boş liste; eşten gelen çıktı yeniden süzülür; nabız özeti çıktıyı eşe taşır; tests/test_ajan_cikti.py MaskeTesti + CiktiTesti geçer, ruff ve mypy temiz (taslak çalışma ağacında var: doğrula, eksiği tamamla)
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/gizlilik.py,motor/yolharitasi/operasyon.py
  - sade:: Ekran çıktısındaki şifre ve anahtarlar gizlenir, her ajanın son satırları hazırlanır
  - karar:: K-0720
  - kanit:: test 7/7 tests/test_ajan_cikti.py (MaskeTesti+CiktiTesti); 12 dosyalık takım 124 test, tek hata önceden var (test_kos_surucu.py:24 text=True kodlama, benim dosyam değil); ruff temiz; mypy 181 dosya temiz; dosya: motor/yolharitasi/gizlilik.py, motor/yolharitasi/operasyon.py
- [x] **17b** Ajan araç sonucunun metnini son N satır halkası olarak kayda yaz [id:: eko-kpt-17b] [dependsOn:: eko-kpt-17a] ^eko-kpt-17b
  - ust:: eko-kpt-17
  - kabul:: Akış okuyucusu araç sonucu gelince sonucun metnini (tool_result içeriği) alır; tek sürücüde ve yuvada ajan kaydına son N satır halkası olarak, yazarken maskeli düşer; ajan özeti bu alanı okur (tek sürücü kaydı dahil); sonuç metni yoksa alan boş kalır, uydurulmaz; tests/test_ajan_cikti.py içinde akıştan halkaya testi geçer
  - boyut:: M
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/kos.py, motor/yolharitasi/yuva.py, tests/test_ajan_cikti.py
  - sade:: Ajan bir iş bitirince ekrana düşen sonucun son satırları kayda yazılır
  - karar:: K-0730
  - oncelik:: P3
  - kanit:: test 2298/2298 geçti, 13 atlandı (etkilenen testler); tests/test_ajan_cikti.py 11/11 (akıştan halkaya, tek sürücü ve yuva, ajan özeti); ruff temiz; mypy 182 dosya temiz; motor kodu EKO-KPT-21 ile zaten yerinde (kos.py, yuva.py), bu işte yalnız tek sürücü kaydı -> ajan özeti testi eklendi; yalnız terminal araçlarının sonucu kayda girer (okunan dosya içeriği girmez); dosya: tests/test_ajan_cikti.py
- [x] **17c** Canlı koşu panelinde ajanın son terminal çıktısı kutusu [id:: eko-kpt-17c] [dependsOn:: eko-kpt-17a] ^eko-kpt-17c
  - ust:: eko-kpt-17
  - kabul:: Her ajanın açılır ayrıntısında son terminal çıktısı kaçışlı ve kaydırılabilir kutuda görünür; iki makinenin ajanlarında da (eş nabızla gelen) çıkar; çıktı yoksa 'kayıt yok' yazar, uydurulmaz; tests/test_ajan_cikti.py PanelTesti geçer (taslak çalışma ağacında var: doğrula)
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: harita/kokpit.js, tests/test_ajan_cikti.py
  - sade:: Panelde her ajanın son ekran çıktısı görünür, yoksa yok diye yazar
  - karar:: K-0740
  - oncelik:: P3
  - kanit:: tests/test_ajan_cikti.py PanelTesti dahil, paket test listesi + test_ajan_cikti: 366 test OK (2 atlandı); uvx ruff check . temiz; mypy motor: 182 dosyada sorun yok; dosya: harita/kokpit.js (opCikti)
- [-] **22** Sorgu düzeltmesi: EKO-KPT-21 ('Ajanın son terminal çıktısını yuva kaydına yaz') ile EKO-KPT-17b (' [id:: eko-kpt-22] ^eko-kpt-22
  - efor:: sonnet-medium
  - bulundu:: eko-kpt-21
  - alinti:: yol-haritasi/alanlar/Ekosistem/FAZ 7 Profesyonel kokpit 3 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren.md:17#285f0234
  - iptal:: yapıldı: EKO-KPT-21 iptal edildi (K-0767)
