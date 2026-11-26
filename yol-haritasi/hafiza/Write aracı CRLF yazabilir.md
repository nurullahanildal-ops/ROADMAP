# Write aracı CRLF yazabilir

- Tarih: 2026-11-26

## Belirti
Write ile açılan .md ve .py dosyalarında satır sonu CRLF çıkabilir; LF kuralı (.gitattributes) ve not karmaları kayar

## Sebep
Windows’ta Write aracı satır sonunu CRLF seçebiliyor; depo LF ister (CLAUDE.md, TASARIM §18)

## Çözüm
Notları motor yazsın (bicim.not_yaz newline=LF). Elle Write yapılan dosyada CRLF varsa LF’e çevir

## Nasıl yakalanır
Dosyada CR ara (git diff --check ya da grep -c $'\r')
