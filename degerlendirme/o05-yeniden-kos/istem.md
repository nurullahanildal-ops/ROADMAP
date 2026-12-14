# Düşen test modülü yeniden koşulmuyor

`yeniden.py` içindeki `kos(moduller, calistir, yeniden)` her modülü `calistir(modul)` ile koşar (True = geçti).
`yeniden` parametresi yok sayılıyor ve `calistir` istisna atınca bütün koşu çöküyor.

İstenen:
- Düşen modül en çok `yeniden` kez daha denenir. İlk denemede geçen bir daha koşulmaz.
- Sonuç `{"gecti": [...], "kararsiz": [...], "dustu": [...]}`: `kararsiz` önce düşüp sonra geçenler, `dustu` hiç
  geçmeyenler. Her listede giriş sırası korunur.
- `calistir` istisna atarsa o deneme düşmüş sayılır, koşu sürer.
- Bir modül en çok `1 + yeniden` kez koşulur.
- `yeniden` negatifse `ValueError`.
- Yeniden denemeler, ilk tur bütün modüller için bittikten sonra yapılır (önce hepsi bir kez, sonra düşenler).
