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
  - soru:: Yarım hat denemesi (Varez Modelleme Agent kopyası) 20 adımın 19'unu geçti, son adım tek onay turu: 12 konu (amaç cümlesi, taban testi, 5 sorgu bulgusu, 2 araç önerisi, boşluk, toplama, ayıklama). Kopyada nasıl cevaplayayım? Asıl projeye dokunulmaz; onaylıyor musun?
  - sorun:: S-0050
  - karar:: K-0191
  - onay:: kişi 2026-11-30: Evet, yap: yol haritası bitince ikinci projenin kopyasında yh yarim --hepsi kişi… (panelden, 2026-11-30) (K-0183)
  - secenek:: Hepsi önerildiği gibi (hepsi)
  - secenek:: Hepsi önerildiği gibi ama taban testi çalışmasın (hepsi; 2: hayır)
  - secenek:: Konuları tek tek ben cevaplayacağım
  - oneri:: Hepsi önerildiği gibi (hepsi)
  - bulunan:: 5/5
  - [ ] **12a** Kopyada onay turu 'hepsi' cevabıyla bitirilir, hat 20/20 tamamlanır, ilk devir kartı alınır [id:: yay-her-12a] ^yay-her-12a
    - kabul:: Varez Modelleme Agent geçici kopyasında yh yarim --hepsi onay turu K-0191 (hepsi) ile sürer; 20/20 adım geçer ya da takıldığı adım yazılır; ilk devir kartı metni rapora alınır; asıl projede git status değişmez
    - boyut:: M
    - efor:: sonnet-medium
    - dosyalar:: yol-haritasi/rapor/yarim-hat-gercek-deneme.md
    - sade:: Gerçek projenin kopyasında son onay adımı cevaplanır, hat sonuna kadar koşar.
    - soru:: YAY-HER-12a Gerçek projenin kopyasında son onay adımı cevaplanır, hat sonuna kadar koşar: bu alandaki işler senin onayınla yürür. Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır); onaylıyor musun?
    - sorun:: S-0051
    - secenek:: Evet, yap: Varez Modelleme Agent geçici kopyasında yh yarim --hepsi onay turu K-…
    - secenek:: Bekle: önce öbür işler bitsin, sonra sor
    - secenek:: Hayır: Gerçek projenin kopyasında son onay adımı cevapla… yapılmasın
    - oneri:: Evet, yap: Varez Modelleme Agent geçici kopyasında yh yarim --hepsi onay turu K-…
    - karar:: K-0193
    - onay:: kişi 2026-12-01: Evet, yap: Varez Modelleme Agent geçici kopyasında yh yarim --hepsi onay turu K-… (panelden, 2026-12-01) (K-0193)
  - [ ] **12b** Deneme kaydı: sorulan soru sayısı, takılan adımlar, bulunan hatalar madde olarak bağlanır [id:: yay-her-12b] [dependsOn:: yay-her-12a] ^yay-her-12b
    - kabul:: rapor dosyasında: kişiye sorulan soru sayısı (olaylar.jsonl sayımı), takılan adım listesi, ilk devir kartı, bulunan hataların madde kodları (MOT-BAS-66..70 ve yeni çıkanlar, her biri --bulundu YAY-HER-12); 'yh ders ekle' ile en az 1 ders; rapor uydurma sayı içermez
    - boyut:: S
    - efor:: sonnet-medium
    - dosyalar:: yol-haritasi/rapor/yarim-hat-gercek-deneme.md
    - sade:: Denemede kaç soru soruldu, nerede takıldı, hangi hatalar çıktı yazılır.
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
- [ ] **15** Sorgu düzeltmesi: Amacın yarısının dayandığı en riskli varsayım (gerçek projede çalışma) 'harita b [id:: yay-her-15] ^yay-her-15
  - kaynak:: K-0200
  - efor:: sonnet-medium
  - soru:: YAY-HER-15 Sorgu düzeltmesi: Amacın yarısının dayandığı en riskli varsayım (gerçek projede çalışma)…: bu alandaki işler senin onayınla yürür. Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır); onaylıyor musun?
  - sorun:: S-0052
  - secenek:: Evet, yap: Sorgu düzeltmesi: Amacın yarısının dayandığı en riskli vars…
  - secenek:: Bekle: önce öbür işler bitsin, sonra sor
  - secenek:: Hayır: Sorgu düzeltmesi: Amacın yarısının dayandığı en r… yapılmasın
  - oneri:: Evet, yap: Sorgu düzeltmesi: Amacın yarısının dayandığı en riskli vars…
  - karar:: K-0206
  - onay:: kişi 2026-12-01: Evet, yap: Sorgu düzeltmesi: Amacın yarısının dayandığı en riskli vars… (panelden, 2026-12-01) (K-0206)
