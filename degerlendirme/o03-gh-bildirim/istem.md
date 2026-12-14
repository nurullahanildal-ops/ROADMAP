# CI'daki düşen test bildirimi yanlış dosyayı ve yanlış satırı gösteriyor

`bildirim.py` içindeki `bildirimler(cikti, kok)` unittest çıktısındaki her `FAIL:` / `ERROR:` bloğundan bir GitHub
Actions bildirimi üretir:

```
::error file=<yol>,line=<satır>,title=Test düştü::<test>: <istisna satırı>
```

Hatalar:
- `file` ve `line` son çerçeveden alınıyor; o çerçeve çoğu zaman kitaplıktır (`unittest/case.py`). `kok` altındaki son
  çerçeve kullanılmalı; yol `kok`a göreli ve `/` ile yazılmalı. `kok` altında çerçeve yoksa `file=` ve `line=` hiç
  yazılmaz (`::error title=Test düştü::...`).
- İleti olarak geri izlemeden sonraki ilk satır alınıyor; bu çoğu zaman fark satırı (`- a`, `+ b`, `?`). İleti istisna
  satırı olmalı: geri izleme çerçevelerinden sonraki ilk girintisiz satır.
- Özel karakterler kaçırılmalı. İleti: `%` → `%25`, `\r` → `%0D`, `\n` → `%0A`. Özellik değerleri (`file`, `title`)
  bunlara ek olarak `:` → `%3A`, `,` → `%2C`.

Windows (`C:\...`) ve POSIX yolları ikisi de tanınmalı; `kok` iki biçimde de verilebilir.
