# Değerlendirme görevleri (`yh eval`, P32)

Bir motor + modelin `yh kos` işçisi olarak iş görüp göremeyeceğini ölçen görev seti.

- `kNN-*`: küçük kod görevi (10), `oNN-*`: orta kod görevi (5). Her biri depo geçmişindeki gerçek bir düzeltmeden
  sadeleştirildi; `gorev.toml` içindeki `kaynak` commit ya da maddeyi gösterir.
- `aNN-*`: araç çağrısı görevi (10). Model dosyayı gerçekten okumalı / yazmalı / komutu çalıştırmalı. Araç çağrısını
  düz metin olarak yazan, boş çıktı veren ya da hiç araç kullanmayan model `kaldı` sayılır.

Her görev klasörü:

- `gorev.toml`: `tur` (`kod` | `arac`), `boy` (`kucuk` | `orta` | `arac`), `kaynak`, `sure` (sn), isteğe bağlı `kabul`
  (varsayılan `{python} -m unittest discover -s kabul -q`). `[cozum] sil` yalnız çözüm doğrulamasında silinecek dosyalar.
- `istem.md`: işçiye giden istem.
- `baslangic/`: geçici çalışma ağacına kopyalanan dosyalar.
- `kabul/`: kabul testi. İşçi bitince ağaca taze kopyalanır; işçi görmez, değiştirse de sayılmaz.
- `cozum/`: başvuru çözümü. `tests/test_degerlendirme.py` her görevin başta düştüğünü ve çözümle geçtiğini denetler.

Komutlar:

    yh eval [--motor claude|opencode] [--model X] [--gorev AD] [--sure SN] [--json]
    yh eval yeterlilik --model X [--sonuc DOSYA]   # araç >= 9/10 ve kod >= %70: eval/yeterli.json
    yh eval karsilastir A B

Sonuçlar `.yolharitasi/onbellek/eval/` altında (`[onbellek] yer` ile değişir); git izlemez.
