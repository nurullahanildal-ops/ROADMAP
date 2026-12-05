# PowerShell -match Türkçe yerelde A-Z kümesi I/i harfini kaçırır

- Tarih: 2026-12-05

## Belirti
Uzak süreç kapatma betiği base64 komut satırının yalnız ilk 38 karakterini yakaladı, hiçbir süreç eşleşmedi

## Sebep
-match büyük/küçük harf duyarsız; tr-TR kültüründe [A-Za-z] noktalı/noktasız i eşlemesi yüzünden I ya da i dışarıda kalır

## Çözüm
Harf kümeli desenlerde -cmatch kullan; küme iki harf boyunu zaten içersin

## Nasıl yakalanır
PowerShell betiğini yalnız metin olarak değil, sahte Get-CimInstance / taskkill ile gerçek powershell'de koşan testle dene
