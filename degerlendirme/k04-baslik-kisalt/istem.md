# Kısaltılan başlık alıntı ya da parantez ortasında kesiliyor

`baslik.py` içindeki `kisalt(baslik, sinir)` uzun başlığı kısaltıyor ama kelime, alıntı ve parantez ortasından kesiyor.

Kurallar:
1. `len(baslik) <= sinir` ise başlık aynen döner.
2. Değilse `baslik[:sinir - 1]` içindeki son boşluktan kesilir, sağdaki boşluk atılır, sonuna `…` eklenir.
   Boşluk yoksa sert kesim: `baslik[:sinir - 1] + "…"`.
3. Kalan parçada kapanmamış bir `(`, `«` ya da tek sayıda `"` varsa, kapanmamış ilk açılışın önünden kesilir
   (sağdaki boşluk atılır) ve `…` eklenir.
4. 3. kural boş metin bırakırsa sert kesim (2. kuraldaki gibi).
5. Sonuç hiçbir zaman `sinir`den uzun olmaz.

Örnek: `kisalt('Sorgu "uzun alıntı burada biter" sonra', 20)` → `Sorgu…`.
