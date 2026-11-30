---
tur: alan
kategori: "[[Yayın]]"
kod: YAY-HER
kilometre: "[[v0.1 Özel yetenek reposu]]"
kaynak: "[[00 Proje Tanıtımı]]"
---
# Herkese açık sürüm (5. parça)

- [ ] **12** Gerçek ikinci projede yarım hat baştan sona denenir [id:: yay-her-12] ^yay-her-12
  - kabul:: yol haritası bitince ikinci projenin kopyasında yh yarim --hepsi kişi gözetiminde; kayıt: sorulan soru sayısı, takılan adım, ilk devir kartı; bulunan hata madde olur
  - efor:: sonnet-medium
  - kisi:: onay
  - kaynak:: K-0163
  - sade:: Yarım proje hattı bir kez gerçek bir projede baştan sona sınanır.
  - soru:: YAY-HER-12 Yarım proje hattı bir kez gerçek bir projede baştan sona sınanır: bu iş senin onayını istiyor (onay). Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır); onaylıyor musun?
  - sorun:: S-0050
  - secenek:: Evet, yap: yol haritası bitince ikinci projenin kopyasında yh yarim --hepsi kişi…
  - secenek:: Bekle: önce onay işini ben yapayım
  - secenek:: Hayır: Yarım proje hattı bir kez gerçek bir projede başt… yapılmasın
  - oneri:: Evet, yap: yol haritası bitince ikinci projenin kopyasında yh yarim --hepsi kişi…
  - karar:: K-0183
  - onay:: kişi 2026-11-30: Evet, yap: yol haritası bitince ikinci projenin kopyasında yh yarim --hepsi kişi… (panelden, 2026-11-30) (K-0183)
- [ ] **13** Token tasarrufu ikinci projede gerçek sayımla ölçülür [id:: yay-her-13] [dependsOn:: yay-her-12] ^yay-her-13
  - kabul:: ikinci projede 3 soru türü (nerede kaldık, dosya yeri, karar) motorlu ve motorsuz; oturumun gerçek girdi token sayısıyla; sonuç K-0071'e yazılır
  - efor:: sonnet-medium
  - kaynak:: K-0170
  - sade:: Token tasarrufu iddiası gerçek bir projede gerçek sayımla doğrulanır.
- [-] **14** Bekçi öteki projenin adını depo dışındaki listeden arasın [id:: yay-her-14] ^yay-her-14
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/gizlilik.py, tests/test_bekci.py, tests/test_amac.py, tests/test_devir.py, tests/test_sablon_3b.py, tests/test_sorun.py, tests/test_sorun_guvenlik.py, tests/test_yarim_uctan_uca.py
  - kaynak:: F-0004
  - sade:: Başka projenin adı depoya sızarsa test hemen yakalar, ad depoya yazılmaz.
  - iptal:: yanlış alan: son evrede kapanamaz; iş MOT-SRG'ye taşındı
