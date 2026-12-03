---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (16. parça)

- [x] **121** Önlem: Kişiye verilen kopyalama komutu PowerShell sözdiziminde olmalı [id:: mot-bas-121] ^mot-bas-121
  - oncelik:: P1
  - ders:: Kişiye verilen kopyalama komutu PowerShell sözdiziminde olma
  - kaynak:: ders Kişiye verilen kopyalama komutu PowerShell sözdiziminde olma
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: test 6/6 · dosya: tests/test_elle_komut_121.py · dosya: motor/yolharitasi/elle_komut.py · ruff temiz · mypy temiz
- [x] **122** Önlem: Tam takım kırığı commitsiz düzeltmeden [id:: mot-bas-122] ^mot-bas-122
  - oncelik:: P1
  - ders:: Tam takım kırığı commitsiz düzeltmeden
  - kaynak:: ders Tam takım kırığı commitsiz düzeltmeden
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: test 18/18 (tests.test_tam_takim_agac_122 + tests.test_test_secimi_92) · dosya: tests/test_tam_takim_agac_122.py · dosya: motor/yolharitasi/tam_takim_agac.py · ruff temiz · mypy temiz
- [x] **123** Önlem: Tam takım kırık: test commit'li, kodu commit dışı [id:: mot-bas-123] ^mot-bas-123
  - oncelik:: P1
  - ders:: Tam takım kırık test commit'li, kodu commit dışı
  - kaynak:: ders Tam takım kırık test commit'li, kodu commit dışı
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: test 62/62 (tests.test_commit_kod_eksik_123 5/5 + koruma'ya bağlı 9 dosya) · dosya: tests/test_commit_kod_eksik_123.py · dosya: motor/yolharitasi/koruma.py · ruff temiz · mypy temiz
- [x] **120a** Kapanış kapısında .jsonl olay günlüğü alıntısını muaf tut (K-0246) [id:: mot-bas-120a] ^mot-bas-120a
  - ust:: mot-bas-120
  - kabul:: kapanis_engeli alıntı .jsonl ise boş döner, öteki dosyalarda K-0202 engeli sürer; yeni test 2+ durum geçer
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/sorgu_uygula.py,tests/test_kapanis_jsonl_120.py
  - sade:: Hiç değişmeyen olay günlüğünden alıntılı bulgu düzeltmeyi kilitlemesin.
  - kanit:: kapanis_engeli .jsonl alıntısında boş döner (K-0246), .md/.json'da K-0202 sürer; tests/test_kapanis_jsonl_120.py 4/4, ilgili 9 test modülü 50 test OK (1 beklenen hata); ruff temiz, mypy temiz
- [x] **120b** Ana oturum yönlendirmesini doğrula ve kapat (korunan yol işi işçiye gitmez) [id:: mot-bas-120b] [dependsOn:: mot-bas-120a] ^mot-bas-120b
  - ust:: mot-bas-120
  - kabul:: test_ana_oturum_120 4/4 geçer; korunan yola dokunan madde paketi ana oturumu söyler; kapanış kapısı engel vermez
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/kos.py,tests/test_ana_oturum_120.py
  - sade:: Korunan klasöre yazan iş arka plan işçisine değil, kişinin oturumuna gider.
  - oncelik:: P3
  - kanit:: test_ana_oturum_120 4/4 OK; bağlı 65 dosya 740 test OK (8 atlandı); ruff temiz; mypy 136 dosya temiz; kos.ana_oturum_gerekir + paket korunan maddede 'yürüt: bu sohbet' yazar (test_paket_korunan_maddede_ana_oturum_yazar)
