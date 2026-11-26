# yol-haritasi (`yh`) — depo kuralları

Her projede kullanılacak yol haritası skill'i ve motoru. Tasarımın tek kaynağı `docs/TASARIM.md`; tamamı okunmaz, işin gerektirdiği
bölüm (§) okunur. İlk pilot VAREZ (`C:\Projeler\Varez Şirket`, R-109).

- **Dil:** belgeler ve kullanıcıya görünen metin Türkçe, düz ve kısa.
- **Python:** yalnız standart kitaplık, 3.11+. Çalıştırma: `py -3.12 -m yolharitasi …` (`motor/` PYTHONPATH'te). Venv yok: bu
  makinede yeni venv `python.exe` Uygulama Denetimi'ne takılıyor.
- **Test:** `py -3.12 -m unittest discover -s tests -t .`; `uvx ruff check .` ve `uvx mypy motor` temiz olmalı.
- **Satır sonu:** LF (`.gitattributes`). Write aracı CRLF yazabilir; kontrol et.
- **Sınır:** commit ve push kişiye sorulur. Paket ya da eklenti kurulumu, ağdan indirme ve proje deposuna (VAREZ vb.) yazma da kişiye
  sorulur. Kişinin Obsidian notlarının gövdesine kod dokunmaz.
- **Hafıza:** dersler `yol-haritasi/hafiza/` (`yh ders ekle`); BEYİN yalnız okunur, yazılmaz (K-0012). Hata çözülünce ya da yöntem
  oturunca ders yazılır.
- **Kanıt:** test sonucu, commit, ölçüm uydurulmaz. Yarım iş yarım diye yazılır.
- **İlerleme:** bu depo kendi yöntemiyle ilerler. Sıradaki iş `yol-haritasi/` haritasından gelir. Oturum sonunda `devir` kartı verilir
  (Y2'den önce elle, aynı biçimde: TASARIM §9).
