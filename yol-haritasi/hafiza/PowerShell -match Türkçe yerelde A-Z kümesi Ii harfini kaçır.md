# PowerShell -match Türkçe yerelde A-Z kümesi I/i harfini kaçırır

- Tarih: 2026-12-05

## Belirti
[soylendi] Uzak süreç kapatma betiği base64 komut satırının yalnız ilk 38 karakterini yakaladı, hiçbir süreç eşleşmedi

## Sebep
[soylendi] -match büyük/küçük harf duyarsız; tr-TR kültüründe [A-Za-z] noktalı/noktasız i eşlemesi yüzünden I ya da i dışarıda kalır

## Çözüm
[soylendi] Harf kümeli desenlerde -cmatch kullan; küme iki harf boyunu zaten içersin

## Nasıl yakalanır
[soylendi] PowerShell betiğini yalnız metin olarak değil, sahte Get-CimInstance / taskkill ile gerçek powershell'de koşan testle dene
