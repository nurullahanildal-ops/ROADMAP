---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-CKR
kilometre: "[[FAZ 3 Ortak sözleşmeler ve çekirdek]]"
---
# FAZ 3 Ortak sözleşmeler ve çekirdek (3. parça)

- [x] **12a** Görünen adlar [id:: eko-ckr-12a] ^eko-ckr-12a
  - ust:: eko-ckr-12
  - kaynak:: [[F-0088 Şirket haritası ve proje hiyerarşisi]]
  - sade:: motorlar Varez'deki işlevine göre adlarıyla kayda girer; klasör adı taşımada değişir
  - dosyalar:: yol-haritasi/eko/
  - efor:: sonnet-medium
  - oncelik:: P3
  - kanit:: dosya: yol-haritasi/eko/projeler.toml · 11 kayıt K-0659 görünen adlarıyla, sema.dogrula 0 hata · test 98/98
  - bulunan:: 0/1
- [?] **12b** Motor projeleri kaydı [id:: eko-ckr-12b] [dependsOn:: eko-ckr-12a] ^eko-ckr-12b
  - ust:: eko-ckr-12
  - kaynak:: [[F-0088 Şirket haritası ve proje hiyerarşisi]]
  - sade:: Varez ve motor depoları kayda alınır; başka depoya yazım kişi onayıyla
  - dosyalar:: yol-haritasi/eko/
  - efor:: sonnet-medium
  - oncelik:: P3
  - kisi:: onay
  - soru:: EKO-CKR-12b Varez ve motor depoları kayda alınır; başka depoya yazım kişi onayıyla: bu iş senin onayını istiyor (onay). Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır); onaylıyor musun?
  - sorun:: S-0171
  - secenek:: Evet, yap: Varez ve motor depoları kayda alınır; başka depoya yazım ki…
  - secenek:: Bekle: önce onay işini ben yapayım
  - secenek:: Hayır: Varez ve motor depoları kayda alınır; başka depoy… yapılmasın
  - oneri:: Evet, yap: Varez ve motor depoları kayda alınır; başka depoya yazım ki…
- [x] **13** alt:: alanı bilinen alanlara girsin [id:: eko-ckr-13] ^eko-ckr-13
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/bicim.py,tests/test_eko_sirket.py
  - sade:: şirket haritasındaki alt iş bağı denetimde bilinmeyen alan uyarısı vermesin
  - bulundu:: eko-ckr-11a
  - karar:: K-0689
  - oncelik:: P3
  - kanit:: test 297/297 (24 dosya, tests/test_eko_sirket.py dahil) · ruff/mypy temiz · dosya: motor/yolharitasi/bicim.py, tests/test_eko_sirket.py
- [x] **14** Proje listesi görünen adı gösterir [id:: eko-ckr-14] ^eko-ckr-14
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/eko/katalog.py,tests/test_eko_katalog.py
  - sade:: proje listesinde motorlar görünen adlarıyla da yazılır
  - bulundu:: eko-ckr-12a
  - karar:: K-0691
  - kanit:: test 93/93 tests/test_eko_katalog.py ve ilgili eko testleri · ruff/mypy temiz · dosya: motor/yolharitasi/eko/katalog.py · dosya: tests/test_eko_katalog.py
- [ ] **15** Hafif kimlikten harita köküne yönlenme [id:: eko-ckr-15] ^eko-ckr-15
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/ayar.py,tests/test_uzak_harita.py
  - sade:: proje klasöründen çalıştırılan komut hafif kimliği okuyup doğru haritayı kendisi bulsun
  - bulundu:: eko-ckr-7b
  - oncelik:: P3
- [ ] **16** Yarım hat ayrı kod kökünde çalışır [id:: eko-ckr-16] ^eko-ckr-16
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/yarim.py,motor/yolharitasi/yarim_hepsi.py,skills/yh-kur/SKILL.md,tests/test_uzak_harita.py
  - sade:: haritası ayrı depoda duran yarım projede de devralma hattı kodu görsün
  - kuyruk:: sonra
  - bulundu:: eko-ckr-7b
  - karar:: K-0701
  - oncelik:: P3
