# takılı iç onarım tavanda yer tuttu, koşu durdu

- Tarih: 2026-12-10

## Belirti
[soylendi] iki makinede 'sırada hazır madde yok (N açık yaprak kapı / bekleme arkasında)', bekleyen soru 0; hazır maddeler 'iç onarım tavanı dolu (K-0232)' nedeninde

## Sebep
[soylendi] ic_onarim.bekler boş yeri harita sırasıyla kuyruk başına veriyordu; baştakiler kişi onayı, [!] ya da bağımlılık bekliyordu

## Çözüm
[soylendi] ic_onarim.takili: takılı aktif ya da kuyruk maddesi yer tutmaz, boş yer ilerleyebilen kuyruk başına geçer (6835bdc9)

## Nasıl yakalanır
[soylendi] durum 0 soru + hazır madde yok iken açık yaprakları bekleme_nedeni ile grupla; tavan nedeni varken kuyruk başları takılı mı bak
