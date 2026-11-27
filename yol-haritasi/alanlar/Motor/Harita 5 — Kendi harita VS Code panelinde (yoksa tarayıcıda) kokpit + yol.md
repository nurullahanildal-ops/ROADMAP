---
tur: alan
kategori: "[[Motor]]"
kod: MOT-HRT
---
# Harita (5. parça)

- [ ] **13** Pano düzeni: üst şerit, altı kart, sağ ayrıntı, alt şerit; metro sekmede kalır [id:: mot-hrt-13] ^mot-hrt-13
  - kaynak:: [[F-0015 Harita paneli görseldeki pano düzeninde üst şerit, altı kart]]
  - sade:: Harita paneli tek bakışta her şeyi gösteren panoya döner.
  - efor:: sonnet-medium
  - [x] **13a** Pano verisi: haritaveri altı kartın, şeritlerin ve durum çubuğunun alanlarını agac.json'a tek yerden yazar [id:: mot-hrt-13a] ^mot-hrt-13a
    - kaynak:: [[F-0015 Harita paneli görseldeki pano düzeninde üst şerit, altı kart]]
    - sade:: Panonun bütün bilgisi tek dosyadan gelir.
    - efor:: sonnet-medium
    - kanit:: haritaveri.veri: serit (dal, dallar, 6 renk sayisi, surucu hapi), alt_serit (7 gun, son kararlar, gece raporu, limit halkalari), durum_cubugu; harita.json'a yazilir. tests/test_haritaveri_pano.py 4 test; tum paket 672 OK, ruff ve mypy temiz
  - [x] **13b** Yerleşim iskeleti: üst şerit, altı kart ızgarası, sağ ayrıntı, alt şerit; metro görünümü ikinci sekme [id:: mot-hrt-13b] [dependsOn:: mot-hrt-13a] ^mot-hrt-13b
    - kaynak:: [[F-0015 Harita paneli görseldeki pano düzeninde üst şerit, altı kart]]
    - sade:: Panel yeni düzene geçer, eski metro görünümü sekmede kalır.
    - efor:: sonnet-medium
    - kanit:: harita/kokpit.js yerlesimHtml (üst şerit, altı kart, sağ ayrıntı, alt şerit); harita.html Pano/Metro sekmeleri, sekme durumu saklanır; tests/test_harita_yerlesim.py; 675 test OK, ruff+mypy temiz
  - [ ] **13c** Üst şerit: durum ve dal seçicisi, kelimeli renk anahtarı, tema, gece sürücüsü hapı [id:: mot-hrt-13c] [dependsOn:: mot-hrt-13b] ^mot-hrt-13c
    - kaynak:: [[F-0015 Harita paneli görseldeki pano düzeninde üst şerit, altı kart]]
    - sade:: Üstte durum, renkler ve gece koşusu görünür.
    - efor:: sonnet-medium
  - [ ] **13d** Kartlar 1: nerede kaldık + Sürdür, sırada 5, senden beklenen Onayla / Reddet + gece dalı İncele [id:: mot-hrt-13d] [dependsOn:: mot-hrt-13b] ^mot-hrt-13d
    - kaynak:: [[F-0015 Harita paneli görseldeki pano düzeninde üst şerit, altı kart]]
    - sade:: Nerede kalındığı, sıradaki işler ve kişiden beklenenler kartta durur.
    - efor:: sonnet-medium
  - [x] **13e** Kartlar 2: sorunlar, yolda çıkan hatalar (ret ve ders), bitiş halkası + kilometre noktaları [id:: mot-hrt-13e] [dependsOn:: mot-hrt-13b] ^mot-hrt-13e
    - kaynak:: [[F-0015 Harita paneli görseldeki pano düzeninde üst şerit, altı kart]]
    - sade:: Sorunlar, hatalar ve bitişe ne kaldığı kartta durur.
    - efor:: sonnet-medium
    - kanit:: harita/kokpit.js bitis(): SVG bitiş halkası (progressbar, yüzde 0-100 sınırlı) + kilometre noktaları (tam/yolda/boş); harita.html halka ve nokta CSS; sorunlar ve hatalar (ret, ders) kartları mevcut, testli; tests/test_harita_kokpit.py yeni test_bitis_halkasi_ve_noktalar; 691 test OK, ruff+mypy temiz
  - [ ] **13f** Sağ ayrıntı paneli: kabul tik listesi, kanıt, karar / ders, VS Code'da aç, geçmiş [id:: mot-hrt-13f] [dependsOn:: mot-hrt-13b] ^mot-hrt-13f
    - kaynak:: [[F-0015 Harita paneli görseldeki pano düzeninde üst şerit, altı kart]]
    - sade:: Bir işe tıklayınca bütün ayrıntısı sağda açılır.
    - efor:: sonnet-medium
  - [ ] **13g** Alt şerit: 7 günlük özet, son kararlar, gece raporu ve limit halkaları [id:: mot-hrt-13g] [dependsOn:: mot-hrt-13b] ^mot-hrt-13g
    - kaynak:: [[F-0015 Harita paneli görseldeki pano düzeninde üst şerit, altı kart]]
    - sade:: Altta son hafta, kararlar ve gece koşusunun özeti durur.
    - efor:: sonnet-medium
  - [ ] **13h** Durum çubuğu satırı ve düğme eylemleri: Sürdür, Onayla / Reddet, İncele eklentide yh komutuna bağlanır [id:: mot-hrt-13h] [dependsOn:: mot-hrt-13d] ^mot-hrt-13h
    - kaynak:: [[F-0015 Harita paneli görseldeki pano düzeninde üst şerit, altı kart]]
    - sade:: Paneldeki düğmeler gerçekten iş yaptırır.
    - efor:: sonnet-medium
  - [ ] **13i** Kokpit testi her bölüm ve boş durum; ekran görüntüsü kişinin gözüne [id:: mot-hrt-13i] [dependsOn:: mot-hrt-13h, mot-hrt-13c, mot-hrt-13e, mot-hrt-13f, mot-hrt-13g] ^mot-hrt-13i
    - kaynak:: [[F-0015 Harita paneli görseldeki pano düzeninde üst şerit, altı kart]]
    - sade:: Pano testle denenir, son bakışı kişi yapar.
    - efor:: sonnet-medium
