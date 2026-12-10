---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-KSF
kilometre: "[[FAZ 0 Keşif ve ana plan]]"
---
# FAZ 0 Keşif ve ana plan (5. parça)

- [x] **43** Önlem: Masaüstü işi laptopa gitti, masaüstü saatlerce madde almadı [id:: eko-ksf-43] ^eko-ksf-43
  - oncelik:: P1
  - ders:: Masaüstü işi laptopa gitti, masaüstü saatlerce madde almadı
  - kaynak:: ders Masaüstü işi laptopa gitti, masaüstü saatlerce madde almadı
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: makine_alan sınırı (003d27fa), uç dal sınaması (aa5e2a88), motor değişiminde yeniden başlama (ce530c62) önceden koddaydı; bu depoda ayar koruması eklendi: dosya: tests/test_makine_alan_ksf43.py, test 4/4 geçti (bekçi testiyle), satır silinince test kırıldı; test_ekip_kos 37/37; ruff ve mypy temiz
- [x] **44** Önlem: Bitmiş faza madde eklemek faz kapısını yeniden kilitler [id:: eko-ksf-44] ^eko-ksf-44
  - oncelik:: P1
  - ders:: Bitmiş faza madde eklemek faz kapısını yeniden kilitler
  - kaynak:: ders Bitmiş faza madde eklemek faz kapısını yeniden kilitler
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: dosya: tests/test_faz_yeniden_kilit.py, test 166/166 geçti (yeni 3 test + faz, islem, kmkapi, kapı testleri); ruff ve mypy temiz; bitmiş faza eklenen iş çalışılan faza yazılıyor (motor/yolharitasi/sira.py kapali_faz_hedefi, islem.py ekle)
- [x] **45** Önlem: Depo daha uzun yola taşınınca uzun ref okunamaz (git log eşit değil) [id:: eko-ksf-45] ^eko-ksf-45
  - oncelik:: P1
  - ders:: Depo daha uzun yola taşınınca uzun ref okunamaz (git log eşi
  - kaynak:: ders Depo daha uzun yola taşınınca uzun ref okunamaz (git log eşi
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: motor/yolharitasi/eko/tasima.py _uzun_git_yolu: taşıma manifesti, hedefte 260 karakteri aşan .git yolu varsa core.longpaths uyarısını riske yazar; tests/test_eko_tasima.py + tests/test_toplama_uygula.py 51/51 test OK, ruff temiz, mypy motor temiz
- [x] **46** Önlem: Koşu sürerken laptop dalı sınamak masaüstünü işsiz bırakır [id:: eko-ksf-46] ^eko-ksf-46
  - oncelik:: P1
  - ders:: Koşu sürerken laptop dalı sınamak masaüstünü işsiz bırakır
  - kaynak:: ders Koşu sürerken laptop dalı sınamak masaüstünü işsiz bırakır
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kilometre:: [[FAZ 3 Ortak sözleşmeler ve çekirdek]]
  - kanit:: commit f13a48e8; test 54/54 (tests.test_ekip_sina_onceden, test_ekip_kos, test_ekip_esit); ruff temiz; mypy 182 dosya temiz
- [x] **47** Önlem: Klasör ad değiştirme WinError 5: Gezgin izleme tanıtıcısı [id:: eko-ksf-47] ^eko-ksf-47
  - oncelik:: P1
  - ders:: Klasör ad değiştirme WinError 5 Gezgin izleme tanıtıcısı
  - kaynak:: ders Klasör ad değiştirme WinError 5 Gezgin izleme tanıtıcısı
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kilometre:: [[FAZ 6 C diski ve fiziksel düzen]]
  - kanit:: ölçüm: py -3.12 -m unittest tests.test_eko_tasima 38/38 OK; ruff ve mypy (182 dosya) temiz; dosya: motor/yolharitasi/eko/tasima.py, tests/test_eko_tasima.py
- [x] **48** Önlem: VAREZ taşınınca sürüm kapısı düşer [id:: eko-ksf-48] ^eko-ksf-48
  - oncelik:: P1
  - ders:: VAREZ taşınınca sürüm kapısı düşer
  - kaynak:: ders VAREZ taşınınca sürüm kapısı düşer
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kilometre:: [[FAZ 6 C diski ve fiziksel düzen]]
  - kanit:: dosya: motor/yolharitasi/eko/tasima.py; test: tests/test_eko_tasima.py yeni test_surum_kapisi_riski, tests.test_eko_tasima+etki+guvenlik_talimat+dosya_kimlik 62/62; ruff ve mypy temiz
