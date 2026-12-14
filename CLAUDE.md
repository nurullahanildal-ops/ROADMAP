# yol-haritasi (`yh`) — depo kuralları

Kendi başına bir Claude skill'i: yol haritası skill'i ve motoru. Amaç: kişi yeni bir projeye başlarken ya da yarım projede
kaybolmuşken ona yol göstermek. Doğru plan, doğru analiz, doğru soru; dosya düzeni, projenin ana haritası, kişi uyurken ilerleyen
plan; benzerlerini bularak mimariye yardım, araştırmayla fikir geliştirme, büyük yarım projelerde token tasarrufu. Tasarımın tek
kaynağı `docs/TASARIM.md`; tamamı okunmaz, işin gerektirdiği bölüm (§) okunur. Motor kodu belli bir projeye bağlanmaz.
Depo açık (GitHub, 2026-12-06, K-0337): öteki proje adı, e-posta, ev yolu depoda bulunabilir (`[gizlilik] serbest`, K-0292); gizli anahtar, token, şifre asla commit edilmez.

- **Dil:** belgeler ve kullanıcıya görünen metin Türkçe, düz ve kısa.
- **Python:** yalnız standart kitaplık, 3.11+. Çalıştırma: `py -3.12 -m yolharitasi …` (`motor/` PYTHONPATH'te). Venv yok: bu
  makinede yeni venv `python.exe` Uygulama Denetimi'ne takılıyor.
- **Test:** `py -3.12 -m tests.paralel -j 4 --yeniden 1` (sıralı eşi `py -3.12 -m unittest discover -s tests -t .`);
  `uvx ruff@0.17.7 check .` ve `uvx --python 3.12 mypy@2.4.1 motor` temiz olmalı (CI ile aynı sürüm; düz `uvx mypy`
  Uygulama Denetimi'ne takılır; o da takılırsa `uvx --python 3.12 --from mypy==2.4.1 python -m mypy motor`).
- **Satır sonu:** LF (`.gitattributes`). Write aracı CRLF yazabilir; kontrol et.
- **Commit / push:** commit iki makinede de otomatik (kişi kararı 2026-12-05, K-0322); push, main'e birleştirme ve silme
  kişi onayıyla (aşağıda "Mimari serbestlik", 2026-12-13). Force push, `--mirror` ve uzak dal silme yasak.
- **Sınır:** paket ya da eklenti kurulumu, ağdan indirme ve başka proje deposuna yazma kişiye sorulur. Kişinin Obsidian notlarının gövdesine kod dokunmaz.
- **Hafıza:** dersler `yol-haritasi/hafiza/` (`yh ders ekle`); BEYİN yalnız okunur, yazılmaz (K-0012). Hata çözülünce ya da yöntem
  oturunca ders yazılır.
- **Kanıt:** test sonucu, commit, ölçüm uydurulmaz. Yarım iş yarım diye yazılır.
- **İlerleme:** bu depo kendi yöntemiyle ilerler. Sıradaki iş `yol-haritasi/` haritasından gelir. Oturum sonunda `devir` kartı verilir
  (Y2'den önce elle, aynı biçimde: TASARIM §9).

## Çalışma ilkesi (kişinin kuralı, 2026-12-13)

Durmadan, testli, geçici çözüm yok. İş kök nedeninden çözülür; düşen test atlanmaz, silinmez, gevşetilmez. Soru gerekirse
yalnız bitmiş ürünün yapısı için sorulur: seçeneklerle ve gerekçeli öneriyle. Engelde durulmaz: engel yazılır, sıradaki işe geçilir.

## Bitmiş iş

Bir iş ancak altısı birden tutunca bitti sayılır; biri eksikse yarım diye yazılır.

1. Her yeni davranışın unittest'i var; hata düzeltmesinde test önce eski kodda düştüğü gösterilir.
2. Tam takım yeşil: `py -3.12 -m tests.paralel -j 4 --yeniden 1` (gerekirse 3.11 ile de); kararsız çıkan modül not edilir.
3. `ruff` ve `mypy motor` CI'daki sabit sürümle temiz.
4. Kök neden ve çözüm yazılı: commit mesajında; hata çözüldüyse `yh ders ekle` ile ders.
5. `CHANGELOG.md` `[Yayımlanmamış]` güncel; davranış değiştiyse ilgili belge (`docs/`) de.
6. Çalışma ağacı temiz, iş adlı dalda yerel commit'li; testler depoya yazmaz, geçici kopya ve dosya kalmaz.

## Mimari serbestlik

Kod içi mimari kararlar (modül yapısı, ad, algoritma, test düzeni) sorulmadan verilir; gerekçe commit mesajına yazılır.
Kişi onayı gereken dört iş: push, main'e birleştirme (PR dahil), silme (dal, stash, dosya, kayıt) ve dışarı gönderme (ağa
yükleme, başka depoya ya da hizmete yazma). Bunlar onaysız yapılmaz; onay o iş içindir, sonrakine geçmez.

@docs/ajan-yonlendirme.md
