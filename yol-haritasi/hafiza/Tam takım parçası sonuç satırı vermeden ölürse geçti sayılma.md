# Tam takım parçası sonuç satırı vermeden ölürse geçti sayılmasın

- Tarih: 2026-12-03

## Belirti
[soylendi] Arka plan test koşusunda bir parça çöktü (UTF-8 olmayan test dosyası), özet yalnız öbür parçanın Ran satırını topladı, sonuç geçti çıktı

## Sebep
[soylendi] Özet bütün çıktıdaki Ran / FAILED satırlarını topluyordu; sonuç satırı hiç yazmayan süreç görünmüyordu

## Çözüm
[soylendi] Her parça / modül ayrı denetlenir: Ran satırı yoksa ERROR + FAILED (errors=1) sayılır (kos.tam_takim_denetle, HAVUZ_KODU)

## Nasıl yakalanır
[soylendi] Testte bir modülü os._exit ile öldür; sonuç kırık olmalı (tests/test_test_secimi_92.py)
