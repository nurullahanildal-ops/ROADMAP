---
tur: alan
kategori: "[[Motor]]"
kod: MOT-DVR
---
# Devralma metodolojisi (3. parça)

- [x] **20** Belirsiz sorgu bulgusu görünür olsun [id:: mot-dvr-20] ^mot-dvr-20
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/sorgu.py, skills/yh/reference/sorgula.md, docs/TASARIM.md, tests/test_sorgu.py, motor/yolharitasi/kos.py, motor/yolharitasi/olcum.py
  - sade:: sorgu durumu belirsiz sayısını gösterir; başvuru ve tasarım güven eşiğini anlatır
  - kuyruk:: sonra
  - bulundu:: mot-dvr-14a
  - kanit:: bağlı test listesi 435/435 OK (tests.test_sorgu 2 yeni test); uvx ruff check . temiz; mypy koşamadı: Uygulama Denetimi engeli os error 4551. sorgu.py durum() belirsiz sayısını ve eşiği yazar; sorgula.md ve TASARIM §27 güven eşiği 80'i anlatır
- [x] **22** İş ağacında yeni dosya kanıtı reddediliyor [id:: mot-dvr-22] ^mot-dvr-22
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/kanit.py,tests/test_kanit.py
  - sade:: paralel koşuda yeni yazılan dosya bitiş kanıtında kabul edilmiyor
  - kuyruk:: sonra
  - bulundu:: mot-dvr-2a
  - kanit:: test 119/119 (yeni tests/test_kanit.py dahil), ruff temiz; mypy Uygulama Denetimi engeli (os error 4551) yüzünden koşulamadı
- [x] **24** Araç adayı kuralını belgele [id:: mot-dvr-24] ^mot-dvr-24
  - efor:: sonnet-low
  - dosyalar:: docs/TASARIM.md,skills/yh/reference/hat.md
  - sade:: Belgeler eski araç kuralını anlatıyor; yeni aday kuralı yazılmalı
  - bulundu:: mot-dvr-1b
  - kanit:: docs/TASARIM.md ve skills/yh/reference/hat.md araç adayı kuralına (MOT-DVR-1b, arac.py) göre güncellendi; paket test listesi + test_arac, test_arac_zincir: 358 test OK; uvx ruff check . temiz; mypy koşulmadı (yalnız belge); commit yok
- [x] **26** Yan etki listesi onay turu sorusuna ve kurulum eksik öteki özetlere bağlansın [id:: mot-dvr-26] ^mot-dvr-26
  - efor:: sonnet-low
  - dosyalar:: motor/yolharitasi/onaytur.py,motor/yolharitasi/kesif.py,motor/yolharitasi/bosluk.py,skills/yh/reference/hat.md,tests/test_onaytur.py
  - sade:: Zincirdeki onay sorusu yan etkileri de göstersin; eksik kurulum kırık sayılmasın
  - bulundu:: mot-dvr-4a
  - kanit:: onaytur.taban_adimi sorusuna taban.yan_etkiler eklendi; kesif.etki ve bosluk 'kurulum eksik'i kırıktan ayırıyor; hat.md güncel. 21 dosyalık liste + test_taban: 211 test OK (3 atlandı), ruff temiz; mypy Uygulama Denetimi yüzünden koşulamadı
  - bulunan:: 1/1
- [x] **27** İstek sınıflandırma kurulum eksik taban komutunu kırık saymasın [id:: mot-dvr-27] ^mot-dvr-27
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/amac.py,tests/test_amac.py
  - sade:: Eksik kurulum, istek listesinde bozuk özellik gibi görünmesin
  - bulundu:: mot-dvr-26
  - kanit:: amac._kirik eksik komutu atlar; test_dokuz_sinif'e kurulum eksik durumu eklendi; unittest test_amac test_amac_ayar_124 test_kesif_plan test_yarim_uctan_uca: 22 test OK (1 atlandı); ruff temiz; mypy koşmadı (Uygulama Denetimi os error 4551)
- [x] **28** graphify öncelik kalıntıları temizlensin [id:: mot-dvr-28] ^mot-dvr-28
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/backend.py,docs/TASARIM.md,skills/yh/reference/hat.md
  - sade:: Eski graphify önceliğinden kalan ölü kod ve belge cümleleri güncellensin
  - bulundu:: mot-dvr-9a
  - kanit:: backend.py graphify satırı ve ölü Denetim.kaynak alanı silindi; TASARIM (Y4, kod haritası, yöntem kaynakları) ve hat.md 2 cümle kendi stdlib ağına göre güncel; paket test listesi + test_mimari 385 test OK; ruff temiz; mypy (uvx --from mypy python -m mypy motor) 154 dosya temiz
