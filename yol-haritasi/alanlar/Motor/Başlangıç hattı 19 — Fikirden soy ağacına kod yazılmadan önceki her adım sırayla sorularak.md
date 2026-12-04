---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (19. parça)

- [x] **144** Gizlilik testi kırık: tests/test_uzak_2b.py örnek e-postası paket taramasına takılıyor [id:: mot-bas-144] ^mot-bas-144
  - efor:: sonnet-medium
  - dosyalar:: tests/test_uzak_2b.py
  - sade:: Bir test dosyasındaki örnek e-posta adresi gizlilik denetimini kırıyor.
  - kuyruk:: sonra
  - bulundu:: mot-bas-130
  - oncelik:: P3
  - kanit:: test 23/23: py -3.12 -m unittest tests.test_uzak_2b tests.test_gizlilik (paket taraması temiz); ruff ve mypy motor temiz; dosya: tests/test_uzak_2b.py
- [x] **145** Başsız sürücü: komut satırından soru turu açılmıyor; açılınca üç şıklı boyut sorusu kutuya sığmıyor [id:: mot-bas-145] ^mot-bas-145
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/cli.py,motor/yolharitasi/surucu.py,tests/,skills/yh/reference/surucu.md
  - sade:: Dış ajan eksik bilgileri kişiye gerçekten sorabilsin.
  - kuyruk:: sonra
  - bulundu:: mot-bas-136b
  - oncelik:: P3
  - kanit:: test: tests/test_surucu_145.py 3/3; bağlı + surucu listesi 982 test, 1 kırık (test_surucu_1b.test_bekleyen_soruda_kutu, paylaşılan kutu kalıntısı; tek başına 5/5); ruff temiz; mypy temiz; dosya: motor/yolharitasi/surucu.py, motor/yolharitasi/cli.py, skills/yh/reference/surucu.md
  - bulunan:: 1/1
- [x] **146** Başsız sürücü: koşu canlıyken fikir surdur kuyruğa giriyor, dış ajan JSON durum alamıyor [id:: mot-bas-146] ^mot-bas-146
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/kuyruk.py,motor/yolharitasi/cli.py,tests/,skills/yh/reference/surucu.md
  - sade:: Dış ajan koşu sürerken de durumu okuyabilsin.
  - kuyruk:: sonra
  - bulundu:: mot-bas-136b
  - oncelik:: P3
  - kanit:: test 979/979 · dosya: tests/test_surucu_canli_146.py · ruff temiz · mypy temiz
- [x] **147** hat.md amaç bölümüne şablon önerisi sorusunu yaz [id:: mot-bas-147] ^mot-bas-147
  - efor:: sonnet-medium
  - dosyalar:: skills/yh/reference/hat.md
  - sade:: Başlangıç hattı belgesi, yeni şablon sorusunu ve cevabın ne yaptığını anlatır.
  - kuyruk:: sonra
  - bulundu:: mot-bas-138a
  - oncelik:: P3
  - kanit:: test 46/46 · dosya: skills/yh/reference/hat.md · yh hat bolum amac 3325 bayt
- [x] **148** test_surucu_1b ortak soru kutusunu temizlemiyor; geniş listede kırılıyor [id:: mot-bas-148] ^mot-bas-148
  - efor:: sonnet-medium
  - dosyalar:: tests/test_surucu_1b.py
  - sade:: Test, başka testlerin bıraktığı sorular yüzünden boşuna kırılmasın.
  - kuyruk:: sonra
  - bulundu:: mot-bas-145
  - oncelik:: P3
  - kanit:: test 5/5 · dosya: tests/test_surucu_1b.py · geniş liste (778 test, 2 atlandı) hatasız; önce 248 != 1 ile kırılıyordu · ruff, mypy temiz
