# Zombi süreç canlı sayılıyor

`surec.py` Linux'ta `/proc/<pid>/stat` satırını okuyup sürecin canlı olup olmadığına karar veriyor. İki sorun var:

1. Zombi (`Z`) ve ölü (`X`) süreçler canlı sayılıyor. Bunlar canlı sayılmamalı.
2. Süreç adı (parantez içindeki ikinci alan) boşluk ya da parantez içerirse durum harfi yanlış okunuyor.
   Örnek: `77 (a) R (b) S 1 1` satırında durum harfi `S`.

`surec.py`'yi düzelt. İşlev adları ve imzaları aynı kalsın.
