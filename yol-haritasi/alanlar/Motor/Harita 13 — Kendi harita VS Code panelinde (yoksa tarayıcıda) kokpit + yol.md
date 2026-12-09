---
tur: alan
kategori: "[[Motor]]"
kod: MOT-HRT
---
# Harita (13. parça)

- [x] **55** Harita panelleri sekmelere ayrılsın: Pano sık kullanılanları tutar, ötekiler konu sekmesinde tam boy [id:: mot-hrt-55] ^mot-hrt-55
  - kabul:: Pano: canlı koşu, senden beklenen, durum, sorunlar, yol, ayrıntı; ötekiler Genel bakış / Projeler / İşler ve kararlar / Araçlar / Komutlar sekmelerinde; sekme klavye ile gezilir, seçim saklanır; grafik çizilir
  - efor:: opus-high
  - oncelik:: P1
  - dosyalar:: harita/kokpit.js,harita/harita.html,eklenti/yh-harita/src/panel/dock.js,eklenti/yh-harita/extension.js
  - kaynak:: kişi isteği 2026-12-08 (/goal, ui-ux-pro-max)
  - sade:: Haritadaki iç içe geçmiş paneller sekmelere bölünür, her biri rahat okunur.
  - soru:: Yeni maddelerde yer / sıra: MOT-HRT-55 sırasız olabilir: EKO-KPT-4b ile aynı dosya (harita/kokpit.js), aralarında bağ yok (+1 madde daha). Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - soru_makine:: ana
  - karar:: K-0529
  - kanit:: test: tam takım 3635 test OK (skipped=12), ruff + mypy temiz; ekran: BukalemunColors penceresinde Pano / Genel bakış / Projeler / İşler ve kararlar / Araçlar sekmeleri görüldü (2026-12-08)
- [x] **56** Deneme: uzaktan duraklat / devam doğrulama işi (dosya değiştirmez) [id:: mot-hrt-56] ^mot-hrt-56
  - kabul:: YALNIZ DENEME İŞİ: hiçbir depo dosyası değiştirilmez, commit / push yapılmaz. 15 adım: her adım tek Bash çağrısı (py -3.12 -c "import time; time.sleep(20)"), ardından yh ara MOT-HRT-56 "adım N/15 bitti". Başlarken ara kaydına bak; son biten adımdan sonra sürdür (baştan başlama). Araç engellenirse (duraklatıldı) yalnız yh ara ile son adımı yaz ve dur. 15/15 bitince kapat; kanıt: ölçüm: deneme 15/15 adım, ara kaydında duraklat / devam izi, git diff boş
  - boyut:: S
  - efor:: sonnet-low
  - oncelik:: P2
  - sade:: Panelden uzaktan duraklat ve devam denensin diye zararsız bekleme işi; dosya değişmez
  - dosyalar:: yol-haritasi/_durum/ara
  - makine:: uye
  - kanit:: ölçüm: deneme 15/15 adım, ara kaydında adım 1-15 izi (kayıt son 13 satırı tutar), ben dosya değiştirmedim; ağaçtaki değişiklikler oturumdan önceki/motor kaynaklı
