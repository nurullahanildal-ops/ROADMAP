---
tur: alan
kategori: "[[Motor]]"
kod: MOT-EKP
---
# Ekip kipi — her makine GitHub klonundan bağımsız geliştirici (2. parça)

- [x] **10** Bırakılmış iş ve takılan sürücü kendiliğinden geçilir [id:: mot-ekp-10] ^mot-ekp-10
  - kabul:: Öteki makinede koşu yoksa 30 dk sonra alan engeli kalkar, 2 saat iz yoksa madde devralınır; takılan sürücüyü devret kapatıp yenisini başlatır; birleşmemiş dal ve bekleyen sürücü korunur
  - efor:: opus-high
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/ekip_terk.py, motor/yolharitasi/ekip.py, motor/yolharitasi/ekip_kos.py, motor/yolharitasi/sahiplik.py, motor/yolharitasi/kos.py, tests/test_ekip_terk.py
  - dogrulama:: py -3.12 -m unittest tests.test_ekip_terk
  - kaynak:: kişi isteği 2026-12-07: koşu başlamıyorsa denetim ve zorla otomatik olsun
  - sade:: Koşu takılırsa ya da öteki makine işi bıraktıysa sistem bunu kendisi çözer
  - kanit:: test 533/533 (tests/test_ekip_terk.py ve ekip, kos, sahiplik testleri) · dosya: motor/yolharitasi/ekip_terk.py · ruff/mypy temiz
- [x] **11** İki makine aynı karar ve sorun numarasını veriyor [id:: mot-ekp-11] ^mot-ekp-11
  - kabul:: Ekip kipinde K-/S- numarası makineler arasında çakışmaz (ör. üye makine numarayı origin/<ana> + kendi birleşmemiş dallarının en büyüğünden sonra alır ya da makine önekli/aralıklı numara); 2026-12-07 olayı (laptop K-0363/K-0364 ve S-0100/S-0101'i ana ile aynı numarayla açtı, birleşmede notlar çakıştı, laptop koşusu durdu) testle yeniden üretilir ve geçer
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P1
  - sade:: Laptop ile masaüstü aynı karar numarasını verince birleşme çakışıp laptop koşusu duruyor
  - kanit:: dosya: tests/test_ekip_numara.py
  - bulunan:: 1/1
- [x] **13** Paketteki skill yazımı talimatı eski: kişiye kopyalama komutu istiyor [id:: mot-ekp-13] ^mot-ekp-13
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/olcum.py, motor/yolharitasi/elle_komut.py, tests/test_skill_madde_155.py
  - sade:: Skill işinde talimat kişiden dosya kopyalamasını istiyor; ana oturum yazmalı.
  - kuyruk:: sonra
  - bulundu:: mot-ekp-12
  - kanit:: test 38/38 OK (7 dosya) · ruff/mypy temiz · dosya:motor/yolharitasi/olcum.py
  - bulunan:: 1/1
- [x] **14** Koşu belgesi ve eski ders skill dosyası için hâlâ kopyalama komutu anlatıyor [id:: mot-ekp-14] ^mot-ekp-14
  - efor:: sonnet-low
  - dosyalar:: skills/yh/reference/kos.md,yol-haritasi/hafiza/Skill önerisi maddesi .claude yazımında kişiye bağlı.md
  - sade:: Belge ve eski ders, skill işinde kişiden kopyalama istiyor; yeni kurala göre düzeltilmeli.
  - kuyruk:: sonra
  - bulundu:: mot-ekp-13
  - oncelik:: P3
  - kanit:: test 263/263 OK (8 dosya) · ruff/mypy temiz · dosya:skills/yh/reference/kos.md
- [x] **15** İstek I-0021: hata MOT-EKP-11 için çözüm üret [id:: mot-ekp-15] ^mot-ekp-15
  - oncelik:: P0
  - kaynak:: istek I-0021
  - sade:: Panelden gelen hata isteği çözülür.
  - efor:: sonnet-medium
  - bulundu:: mot-ekp-11
  - kanit:: test 345/345 (3 atlandı; ekip, kos, koruma ve ilgili modüller) · ruff/mypy temiz · dosya: tests/test_ekip_kos.py
