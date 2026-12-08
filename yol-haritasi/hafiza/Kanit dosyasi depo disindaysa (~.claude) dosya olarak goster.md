# Kanit dosyasi depo disindaysa (~/.claude) dosya: olarak gosterilemez

- Tarih: 2026-12-08

## Belirti
yh bitti --kanit 'dosya: ~/.claude/CLAUDE.md' -> 'kanit dosyasi yok'

## Sebep
kanit.dosya_kokleri yalnizca depo kokunu ve is agaclarini tarar; depo disi yol bulunamaz

## Çözüm
Kanitta depodaki dosyayi dosya: ile goster; depo disi dosyayi (korunan global yol) duz metinde, dosya: onekisiz anlat
