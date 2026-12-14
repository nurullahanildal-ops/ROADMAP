# yol-haritasi (`yh`) — depo kuralları

Kendi başına bir Claude skill'i: yol haritası skill'i ve motoru. Amaç: kişi yeni bir projeye başlarken ya da yarım projede
kaybolmuşken ona yol göstermek. Doğru plan, doğru analiz, doğru soru; dosya düzeni, projenin ana haritası, kişi uyurken ilerleyen
plan; benzerlerini bularak mimariye yardım, araştırmayla fikir geliştirme, büyük yarım projelerde token tasarrufu. Tasarımın tek
kaynağı `docs/TASARIM.md`; tamamı okunmaz, işin gerektirdiği bölüm (§) okunur. Motor kodu belli bir projeye bağlanmaz.
Depo açık (GitHub, 2026-12-06, K-0337): öteki proje adı, e-posta, ev yolu depoda bulunabilir (`[gizlilik] serbest`, K-0292); gizli anahtar, token, şifre asla commit edilmez.

- **Dil:** belgeler ve kullanıcıya görünen metin Türkçe, düz ve kısa.
- **Python:** yalnız standart kitaplık, 3.11+. Çalıştırma: `py -3.12 -m yolharitasi …` (`motor/` PYTHONPATH'te). Venv yok: bu
  makinede yeni venv `python.exe` Uygulama Denetimi'ne takılıyor.
- **Test:** `py -3.12 -m unittest discover -s tests -t .`; `uvx ruff check .` ve `uvx --python 3.12 mypy motor` temiz olmalı (düz `uvx mypy` Uygulama Denetimi'ne takılır; o da takılırsa
  `uvx --python 3.12 --from mypy python -m mypy motor`).
- **Satır sonu:** LF (`.gitattributes`). Write aracı CRLF yazabilir; kontrol et.
- **Commit / push:** iki makinede de otomatik (kişi kararı 2026-12-05, K-0322); `.claude/settings.json` bunları açar.
  Force push, `--mirror` ve uzak dal silme yasak.
- **Sınır:** paket ya da eklenti kurulumu, ağdan indirme ve başka proje deposuna yazma kişiye sorulur. Kişinin Obsidian notlarının gövdesine kod dokunmaz.
- **Hafıza:** dersler `yol-haritasi/hafiza/` (`yh ders ekle`); BEYİN yalnız okunur, yazılmaz (K-0012). Hata çözülünce ya da yöntem
  oturunca ders yazılır.
- **Kanıt:** test sonucu, commit, ölçüm uydurulmaz. Yarım iş yarım diye yazılır.
- **İlerleme:** bu depo kendi yöntemiyle ilerler. Sıradaki iş `yol-haritasi/` haritasından gelir. Oturum sonunda `devir` kartı verilir
  (Y2'den önce elle, aynı biçimde: TASARIM §9).

@docs/ajan-yonlendirme.md
