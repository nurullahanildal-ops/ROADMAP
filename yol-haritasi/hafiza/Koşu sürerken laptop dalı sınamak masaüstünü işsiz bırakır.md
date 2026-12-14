# Koşu sürerken laptop dalı sınamak masaüstünü işsiz bırakır

- Tarih: 2026-12-10

## Belirti
[soylendi] Masaüstü sürücü canlı, durum 'ekip dalı sınanıyor' 10+ dk, madde başlamıyor; laptop 'plan bitti' bekliyor, ekip_bosta_esitle her 5 dk 'birleşmedi (çakışma)'

## Sebep
[soylendi] kos._sur her commit'ten sonra oto_al'ı sınırsız çağırıyordu (dal başı ~15 dk tam takım); ana dalda zaten düşen bekçi testi her dalı KIRIK saydırdı; harita notu çakışması laptop main'ini kilitledi

## Çözüm
[soylendi] Commit sonrası oto_al kalktı (dallar yalnız boşta alınır); anada_da_duser: düşen test ana dalda da düşüyorsa dal geçer; çakışan dal elle birleştirildi (f13a48e8)

## Nasıl yakalanır
[soylendi] yh kos durum 'ekip dalı sınanıyor' + son basla 10 dk'dan eski; laptopta olaylar.jsonl ekip_bosta_esitle çakışma tekrarı
