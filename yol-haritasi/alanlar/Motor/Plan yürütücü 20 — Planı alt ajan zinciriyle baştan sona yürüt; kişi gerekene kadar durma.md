---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (20. parça)

- [x] **110** Devir 'Yolda' satırı kapanmış ve karara bağlanmış maddenin sorusunu hâlâ bekliyor gösteriyor [id:: mot-kos-110] ^mot-kos-110
  - boyut:: S
  - efor:: sonnet-low
  - sade:: Cevapladığın soru devir kartında hâlâ bekliyor görünmesin.
  - bulundu:: mot-kos-105b
  - kanit:: düzeltme commit 3b2594c7 (kos.sonu_ozeti soru süzgeci); devir düzeyi test eklendi tests/test_devir_yolda_132.py DevirYoldaSoruTesti 3 test; devir+sonu_ozeti 26/26 OK; süzgeç kapalıyken 2 yeni test düşüyor (regresyon yakalanır); tam takım OK (11 atlandı), ruff temiz, mypy 148 dosya temiz
- [ ] **105f** Uzak yuva deneme işi: laptop'taki ajan rapora tek satır yazar [id:: mot-kos-105f] ^mot-kos-105f
  - ust:: mot-kos-105
  - kabul:: dosya laptop'ta commit'lenip geri gelir
  - boyut:: S
  - efor:: sonnet-low
  - oncelik:: P3
  - dosyalar:: yol-haritasi/rapor/uzak-yuva-deneme.txt
  - sade:: İkinci bilgisayardaki ajan zararsız bir dosyaya tek satır yazar.
  - bulundu:: mot-kos-105e
- [ ] **105g** Uzak günlükte yerel komut stderr'i NativeCommandError olarak sarılıyor [id:: mot-kos-105g] ^mot-kos-105g
  - ust:: mot-kos-105
  - boyut:: S
  - efor:: sonnet-low
  - oncelik:: P3
  - dosyalar:: motor/yolharitasi/uzak.py
  - sade:: Uzak koşu günlüğünde gereksiz hata gürültüsü çıkıyor; temizlenir.
  - bulundu:: mot-kos-105e
- [ ] **105h** makine denetle uzak claude sürümünü yerelle karşılaştırsın (takma ad başka modele gidiyor) [id:: mot-kos-105h] ^mot-kos-105h
  - ust:: mot-kos-105
  - boyut:: S
  - efor:: sonnet-medium
  - oncelik:: P2
  - dosyalar:: motor/yolharitasi/makine.py
  - sade:: İkinci makinedeki Claude eskiyse ajan başka modelle çalışır; denetim bunu söyler.
  - bulundu:: mot-kos-105e
- [ ] **105i** makine kur onayla uzak kökü ilk itmeyle doldursun [id:: mot-kos-105i] ^mot-kos-105i
  - ust:: mot-kos-105
  - boyut:: S
  - efor:: sonnet-medium
  - oncelik:: P3
  - dosyalar:: motor/yolharitasi/makine.py
  - sade:: Kurulumdan sonra ikinci makinedeki proje klasörü boş kalmasın.
  - bulundu:: mot-kos-105e
