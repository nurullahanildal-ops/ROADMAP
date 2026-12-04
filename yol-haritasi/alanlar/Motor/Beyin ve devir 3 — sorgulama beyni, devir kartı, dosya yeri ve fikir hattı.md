---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BEY
---
# Beyin ve devir (3. parça)

- [x] **10** Fikir hattında öneri listesi sorudan önce [id:: mot-bey-10] ^mot-bey-10
  - efor:: sonnet-medium
  - sade:: Araştırmadan sonra önce sonuçlar ve öneriler listelenir; sorular seçilen öneriye göre.
  - kanit:: a4f47735
- [x] **11** Devir 'Senden' satırı kişinin koşacağı işi göstermiyor (karar 'ben koşarım' dediğinde) [id:: mot-bey-11] ^mot-bey-11
  - efor:: sonnet-medium
  - sade:: Kişi bir işi kendisi koşacağını söylese de devir kartı ondan bir şey beklemiyor diyor.
  - bulundu:: yay-her-16a
  - oncelik:: P3
  - kanit:: test: py -3.12 -m unittest tests.test_devir tests.test_devir_tazelik tests.test_devir_yolda_132 tests.test_haritaveri tests.test_yh_soru_komut 43/43; ruff ve mypy temiz; gerçek haritada kart (yaz=False): Senden 1 işi sen koşacaksın (YAY-HER-16a py -3.12 tests/e2e/tetik_olc.py)
