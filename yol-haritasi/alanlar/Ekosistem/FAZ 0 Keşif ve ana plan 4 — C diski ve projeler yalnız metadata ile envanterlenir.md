---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-KSF
kilometre: "[[FAZ 0 Keşif ve ana plan]]"
---
# FAZ 0 Keşif ve ana plan (4. parça)

- [x] **31** Önlem: Eklenti testinde kendiliğinden komut gerçek yh komutunu koşar [id:: eko-ksf-31] ^eko-ksf-31
  - oncelik:: P1
  - ders:: Eklenti testinde kendiliğinden komut gerçek yh komutunu koşa
  - kaynak:: ders Eklenti testinde kendiliğinden komut gerçek yh komutunu koşa
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: dosya: tests/test_eklenti_oto_komut.py; test 2/2 (bant_islem ile birlikte geçti); Production kapısı kaldırılmış kopyada 3 alt test 'guncelle' ile düştü
- [x] **32** Önlem: Sahte uzak makine gerçek süzgeçten gevşek olunca hata testte görünmez [id:: eko-ksf-32] ^eko-ksf-32
  - oncelik:: P1
  - ders:: Sahte uzak makine gerçek süzgeçten gevşek olunca hata testte
  - kaynak:: ders Sahte uzak makine gerçek süzgeçten gevşek olunca hata testte
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: dosya: motor/yolharitasi/eko/kapi.py; dosya: tests/test_eko_kapi.py; test 14/14 (tests.test_eko_kapi); süzgeç bellekte @'siz eski hale alınınca test_dokuz_madde_gecer düştü; ruff ve mypy temiz
- [x] **33** Önlem: Test klonunda git kimliği yok: CI'da birleştirme commit'i düşer [id:: eko-ksf-33] ^eko-ksf-33
  - oncelik:: P1
  - ders:: Test klonunda git kimliği yok CI'da birleştirme commit'i düş
  - kaynak:: ders Test klonunda git kimliği yok CI'da birleştirme commit'i düş
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - dosyalar:: tests/__init__.py,tests/test_git_yalitimi.py
  - kanit:: test 2/2 tests.test_git_yalitimi; git kullanan 101 test dosyası tek tek yeşil; ruff ve mypy temiz; dosya: tests/__init__.py; dosya: tests/test_git_yalitimi.py
- [x] **34** Önlem: Dal birleşmedi engeli: yama ana dalda eşdeğerse sahte [id:: eko-ksf-34] ^eko-ksf-34
  - oncelik:: P1
  - ders:: Dal birleşmedi engeli yama ana dalda eşdeğerse sahte
  - kaynak:: ders Dal birleşmedi engeli yama ana dalda eşdeğerse sahte
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: test 224/224 · dosya: motor/yolharitasi/kos.py
- [x] **35** Önlem: Canlı depoda sınama: eşitlik değil ileri gidiş denetlenir [id:: eko-ksf-35] ^eko-ksf-35
  - oncelik:: P1
  - ders:: Canlı depoda sınama eşitlik değil ileri gidiş denetlenir
  - kaynak:: ders Canlı depoda sınama eşitlik değil ileri gidiş denetlenir
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: önlem 0a15afbe (EKO-KTL-10) ile kodda ve testte: kapı eşitlik yerine merge-base --is-ancestor, birleşme izi ve sınama notu denetler; sınama ortasında commit/itme testi geçer · test 22/22 tests/test_eko_kapi.py · bu maddede yeni kod yazılmadı
- [x] **36** Önlem: Öteki projede yapılan denemenin sayımı o projenin günlüğünden, o makinede yapılır [id:: eko-ksf-36] ^eko-ksf-36
  - oncelik:: P1
  - ders:: Öteki projede yapılan denemenin sayımı o projenin günlüğünde
  - kaynak:: ders Öteki projede yapılan denemenin sayımı o projenin günlüğünde
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: iş paketi öteki projenin olay günlüğünden sayım isteyen, makine kısıtı olmayan maddede uyarıyor · test 203/203 tests/test_olcum_yeri_36.py tests/test_kos.py · ruff ve mypy temiz · dosya: motor/yolharitasi/olcum_yeri.py
