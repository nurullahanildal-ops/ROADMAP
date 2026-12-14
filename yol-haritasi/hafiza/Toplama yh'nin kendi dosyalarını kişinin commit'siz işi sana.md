# Toplama yh'nin kendi dosyalarını kişinin commit'siz işi sanar

- Tarih: 2026-11-30

## Belirti
[soylendi] onay turundan sonra her yh komutu '.yolharitasi.toml bulunamadı'; ayar dosyası yh-topla/commitsiz-* dalında

## Sebep
[soylendi] commit'siz iş taşınırken yalnız harita ve önbellek dışlanıyordu, init'in yazdığı ayar dosyası unutulmuştu

## Çözüm
[soylendi] yh'nin yazdığı yollar tek yerden: katman.yh_yollari (harita, .yolharitasi/, .yolharitasi.toml); sayım ve taşıma bunu dışlar

## Nasıl yakalanır
[soylendi] yeni bir yh dosyası eklenince yh_yollari'na da eklenmeli; uçtan uca testte ayar dosyası her turdan sonra yerinde mi bakılır
