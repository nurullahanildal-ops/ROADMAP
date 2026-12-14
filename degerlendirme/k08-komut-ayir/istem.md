# Ayardaki komut metni yanlış ayrılıyor

`komut.py` içindeki `ayir(metin)` ayar dosyasındaki komut metnini argüman listesine çeviriyor. Bugün düz `split(" ")`
kullanıyor; şunlar bozuluyor:

- Birden çok boşluk boş argüman üretiyor.
- Tırnaklı (çift ya da tek) boşluklu yol: `"C:\Program Files\op\op.exe" run` → `['C:\Program Files\op\op.exe', 'run']`
  (tırnaklar atılır, ters bölüler aynen kalır).
- Boş ya da yalnız boşluk metin → `[]`.

Standart kitaplık kullan.
