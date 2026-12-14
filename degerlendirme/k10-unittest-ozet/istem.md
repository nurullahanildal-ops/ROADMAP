# unittest çıktısı yanlış okunuyor

`ozet.py` içindeki `ozet(cikti)` unittest çıktısından `{"kosan": N, "basarili": bool, "dusen": k}` çıkarıyor.
Yanlışlar:

- Tek test koşunca çıktı `Ran 1 test` (tekil); tanınmıyor.
- `basarili` metinde herhangi bir yerde "OK" geçince True oluyor (ör. test adında). Yalnız sonuç satırı `OK` ya da
  `OK (...)` ise başarılı.
- Çıktıda birden çok koşu varsa sonuncusu geçerli.
- `FAILED (failures=2, errors=1)` → `dusen` 3; `skipped`, `expected failures` düşen sayılmaz.

`Ran` satırı yoksa None.
