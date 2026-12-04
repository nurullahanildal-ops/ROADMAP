# PowerShell tek tırnakta .NET regex sonu tek ters bölü geçersiz

- Tarih: 2026-12-04

## Belirti
-notmatch '\WindowsApps\' yerine tek bölü yazılınca hiçbir eşleşme dönmüyor, hata görünmüyor.

## Sebep
Sondaki tek ters bölü regex'te kaçış başlatır, desen geçersiz; ErrorActionPreference SilentlyContinue hatayı yutar.

## Çözüm
Regex'te ters bölü çift yazılır; betik testinde desen metni doğrulanır.

## Nasıl yakalanır
PowerShell betiğinde -match / -notmatch deseni ters bölü ile bitiyor mu?
