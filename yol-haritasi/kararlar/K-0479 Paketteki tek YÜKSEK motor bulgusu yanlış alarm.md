---
tur: karar
id: K-0479
kapsam: madde
kaynak: kisi
tarih: 2026-12-08
dugum: YAY-HER-1c
konu: sorgu
---
# K-0479 Paketteki tek YÜKSEK motor bulgusu yanlış alarm. K-0409 kararı ile K-0411 kararı birbiriyle çelişmiyor: biri YAY-HER-1c maddesi bağını, öteki YAY-HER-1b maddesi bağını siliyor. İki ayrı iş bu. gecis_a, şablondan üretilmiş soru metinlerine Jaccard >= 0.6 uyguluyor; soruların yalnız madde kimliği farklı olduğu için benzerlik yüksek çıkıyor ve iki kayıt 'aynı konuda farklı cevap' sayılıyor. Bu iki kayıt kişinin değil düzen işleminin (sirala) çıktısı, ama kaynak: kisi olarak yazılıyor. Bu yüzden kişi kararı gibi tarandılar.?

- Soru: Paketteki tek YÜKSEK motor bulgusu yanlış alarm. K-0409 kararı ile K-0411 kararı birbiriyle çelişmiyor: biri YAY-HER-1c maddesi bağını, öteki YAY-HER-1b maddesi bağını siliyor. İki ayrı iş bu. gecis_a, şablondan üretilmiş soru metinlerine Jaccard >= 0.6 uyguluyor; soruların yalnız madde kimliği farklı olduğu için benzerlik yüksek çıkıyor ve iki kayıt 'aynı konuda farklı cevap' sayılıyor. Bu iki kayıt kişinin değil düzen işleminin (sirala) çıktısı, ama kaynak: kisi olarak yazılıyor. Bu yüzden kişi kararı gibi tarandılar.?
- Cevap: gecis_a, iki sorunun ve iki cevabın andığı kimlikler farklıysa (K-0409: 1c, K-0411: 1b) çift üretmesin. duzen_uygula ise otomatik düzen kaydını kaynak: kisi yerine ayrı bir kaynakla yazsın (sorgu_uygula.py:236). Bulgu kapatılsın.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Sorgu 4 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-23|MOT-SRG-23]]
<!-- /yh:baglar -->
