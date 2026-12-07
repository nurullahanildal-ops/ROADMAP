---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (25. parça)

- [x] **128e** Kişinin 'ben uygularım / ben yaparım' cevabı maddeyi işçiye açmasın: elle oturum sayılsın [id:: mot-kos-128e] ^mot-kos-128e
  - ust:: mot-kos-128
  - kabul:: sira.elle_oturum_mu yeni kalıp: 'ben' + en çok 2 kelime + (uygula|yap|kos|kur|halled|calistir) fiili; suzgec.cevap: cevap elle_oturum_mu ise maddeye oturum:: elle yazılır (kutu [ ] olsa da sürücü almaz). Kaynak: K-0423 'kartı laptopta ben uygularım' cevabı EKO-KTL-2a'yı işçiye verdi. Test: 'Depo açılınca kartı laptopta ben uygularım', 'Ben yaparım' elle; 'evet yap', 'Onay: yap', 'Uygula (öneri)', 'ben de istiyorum, yapılsın' elle değil; cevap sonrası oturum:: elle yazılı ve sira.kapi(otomatik=True) 'kapı: kişi (elle oturum)'
  - efor:: sonnet-medium
  - oncelik:: P0
  - dosyalar:: motor/yolharitasi/sira.py,motor/yolharitasi/suzgec.py,tests/test_kos_surekli_128.py
  - sade:: Sen 'ben yaparım' dediğin işi koşu kendisi almaya çalışmasın
  - soru:: Yeni maddelerde yer / sıra: MOT-KOS-128e sırasız olabilir: EKO-CKR-6b ile aynı dosya (motor/yolharitasi/sira.py), aralarında bağ yok. Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - karar:: K-0447
  - kanit:: test 668/668 etkilenen test listesi (tests/test_kos_surekli_128.py dahil, 14/14) · dosya: motor/yolharitasi/sira.py · dosya: motor/yolharitasi/suzgec.py · ruff/mypy temiz
- [?] **128f** Kişinin 'ben uygularım' cevabı maddeyi işçiye açmasın: elle oturum sayılsın [id:: mot-kos-128f] ^mot-kos-128f
  - ust:: mot-kos-128
  - kabul:: sira.elle_oturum_mu: 'ben' + en çok 2 kelime + uygula/yap/kos/kur/halled/calistir fiili elle sayılır; suzgec.cevap: cevap elle ise maddeye oturum:: elle yazılır. Kaynak K-0423 (EKO-KTL-2a işçiye gitti). Test: 'kartı laptopta ben uygularım', 'Ben yaparım' elle; 'evet yap', 'Onay: yap', 'Uygula (öneri)' elle değil; cevap sonrası sira.kapi(otomatik=True) elle oturum kapısı
  - efor:: sonnet-medium
  - oncelik:: P0
  - dosyalar:: motor/yolharitasi/sira.py,motor/yolharitasi/suzgec.py,tests/test_kos_surekli_128.py
  - sade:: Sen 'ben yaparım' dediğin işi koşu kendisi almaya çalışmasın
  - soru:: Yeni maddelerde yer / sıra: MOT-KOS-128f sırasız olabilir: EKO-CKR-6b ile aynı dosya (motor/yolharitasi/sira.py), aralarında bağ yok (+1 madde daha). Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
- [?] **129** Sıra denetimi havuzdaki maddeleri saymasın: yeni madde havuzdaki işle 'sırasız olabilir' sorusu almasın [id:: mot-kos-129] ^mot-kos-129
  - kabul:: sorgu_tara._bagsiz_ortak_dosya (M geçişi) ve yh ekle 'yer / sıra' denetimi sira.havuzda(h, m) olan maddeleri (alan durum: havuz ya da onay:: havuz) aday ve karşı taraf olarak atlar; iptal / bitmiş zaten dışarıda. Kaynak: MOT-KOS-128a..d ve 128e eklenirken EKO-CKR-6b (FAZ 3, havuz, dosyalar motor/yolharitasi/) yüzünden her seferinde soru açıldı (K-0405, K-0415, K-0433, K-0439, K-0445). Test: havuzdaki madde ile aynı dosyayı yazan yeni madde bulgu / soru almaz; havuz dışı iki madde eskisi gibi bulgu alır
  - boyut:: S
  - efor:: sonnet-medium
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/sorgu_tara.py,tests/test_sorgu_duzen.py
  - sade:: Dondurulmuş işler yeni işlere gereksiz sıra sorusu açmasın
  - soru:: Yeni maddelerde yer / sıra: MOT-KOS-129 sırasız olabilir: EKO-CKR-6b ile aynı dosya (motor/yolharitasi/sorgu_tara.py), aralarında bağ yok. Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
