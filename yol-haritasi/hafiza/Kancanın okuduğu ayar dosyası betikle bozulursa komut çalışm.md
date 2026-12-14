# Kancanın okuduğu ayar dosyası betikle bozulursa komut çalışmaz

- Tarih: 2026-12-11

## Belirti
[soylendi] .yolharitasi.toml heredoc içindeki betikle yazıldı; ters bölülü yol denetim karakterine döndü, dış eylem kapısı her Bash komutunu TOMLDecodeError ile durdurdu

## Sebep
[soylendi] Betikteki Python dizesinde ters bölü kaçış sayıldı; dosya yazılmadan önce ayrıştırılmadı

## Çözüm
[soylendi] Dosya Write aracıyla yeniden yazıldı; yollar tek tırnak içinde düz bölüyle

## Nasıl yakalanır
[soylendi] Ayar dosyası betikle yazılacaksa yazmadan önce tomllib.loads ile sına, yollarda düz bölü kullan
