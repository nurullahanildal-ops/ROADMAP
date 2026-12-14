# Boşluklu yolda "düzeltme: yol:satır" kanıtı tanınmıyor

`kanit.py` içindeki `duzeltme_yeri(metin)` kanıt metninde `düzeltme: <yol>:<satır>` biçimini arar ve `(yol, satır)`
döndürür. Yolda boşluk olunca tanımıyor.

Tanınması gerekenler:
- `düzeltme: docs/TASARIM.md:42`
- `düzeltme: yol-haritasi/alanlar/Ana not.md:12` (boşluklu yol)
- `` düzeltme: `alanlar/Yeni madde.md:7` `` (ters tırnak içinde)
- `düzeltme: C:\VAREZ\yol haritası\not.md:5` (Windows sürücü harfi)
- Kanıt birden çok satırsa yalnız `düzeltme:` satırı okunur; yol satır sonunu aşmaz.

Bulunamazsa None. Satır numarası int.
