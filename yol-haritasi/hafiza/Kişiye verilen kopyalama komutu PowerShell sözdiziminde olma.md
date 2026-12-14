# Kişiye verilen kopyalama komutu PowerShell sözdiziminde olmalı

- Tarih: 2026-12-03

## Belirti
[soylendi] Korunan yola (.claude/skills) yazım auto modda reddedildi; kişiye mkdir -p && cp komutu verildi, kişi 'kopyaladım' dedi ama dosya oluşmadı; madde 7 denemede kapanmadı

## Sebep
[soylendi] Kişinin kabuğu PowerShell; bash sözdizimi (mkdir -p, &&, /c/ yolu) orada çalışmıyor ya da sessizce başka yere yazıyor

## Çözüm
[soylendi] Kişiye elle komut verirken PowerShell biçimi ver: New-Item -ItemType Directory -Force <dizin>; Copy-Item '<C:\kaynak>' <hedef>; Test-Path <hedef> (True görmeli)

## Nasıl yakalanır
[soylendi] Kişi 'yaptım' dedikten sonra dosyayı ls/cmp ile denetle; yoksa komutun kabuğunu sorgula
