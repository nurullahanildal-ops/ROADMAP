# Limit dolu mu kararı yanlış

`limit.py` içindeki `doldu(satirlar, simdi, esik)` kullanım penceresi dolu mu diye bakıyor. Hatalar:

- Kullanım tam eşikteyken (`>= esik`) dolu sayılmalı; bugün sayılmıyor.
- Sıfırlanma zamanı geçmiş (`resets_at <= simdi`) pencere dolu sayılmamalı.
- Alanı eksik ya da değeri None olan satır yok sayılmalı (bugün KeyError / TypeError).
- Birden çok pencere doluysa en geç sıfırlananı döndür (hepsi açılana kadar beklenir).

Dönüş `(pencere_adı, resets_at)` ya da None.
