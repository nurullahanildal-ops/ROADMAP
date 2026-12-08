---
tur: alan
kategori: "[[Yayın]]"
kod: YAY-HER
kilometre: "[[v0.1 Özel yetenek reposu]]"
kaynak: "[[00 Proje Tanıtımı]]"
---
# Herkese açık sürüm (6. parça)

- [-] **17** Sorgu düzeltmesi: Hız darboğazı jeton değil süre: iş başına jeton 961k (11-30) -> 277k (12-02) düş [id:: yay-her-17] ^yay-her-17
  - kaynak:: K-0236
  - efor:: sonnet-medium
  - alinti:: .yolharitasi.toml:50#e0fdbf54
  - iptal:: Yanlış alana düştü (son evre: proje bitene kadar bekliyordu); Motor/Plan yürütücü altına P0 olarak taşındı
- [ ] **18** Sorgu düzeltmesi: Paketteki tek YÜKSEK motor bulgusu yanlış alarm. K-0409 ile K-0411 birbiriyle çe [id:: yay-her-18] ^yay-her-18
  - efor:: sonnet-medium
  - bulundu:: yay-her-1c
  - alinti:: motor/yolharitasi/sorgu_tara.py:136#61546170
  - soru:: YAY-HER-18 Sorgu düzeltmesi: Paketteki tek YÜKSEK motor bulgusu yanlış alarm. K-0409 ile K-0411 birb…: bu alandaki işler senin onayınla yürür. Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır); onaylıyor musun?
  - sorun:: S-0123
  - secenek:: Evet, yap: Sorgu düzeltmesi: Paketteki tek YÜKSEK motor bulgusu yanlış…
  - secenek:: Bekle: önce öbür işler bitsin, sonra sor
  - secenek:: Hayır: Sorgu düzeltmesi: Paketteki tek YÜKSEK motor bulg… yapılmasın
  - oneri:: Evet, yap: Sorgu düzeltmesi: Paketteki tek YÜKSEK motor bulgusu yanlış…
  - karar:: K-0520
  - onay:: kişi 2026-12-08: Evet, yap: Sorgu düzeltmesi: Paketteki tek YÜKSEK motor bulgusu yanlış… (panelden, 2026-12-08) (K-0520)
  - oncelik:: P3
