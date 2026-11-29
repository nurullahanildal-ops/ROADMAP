---
description: Yol haritası — başından beri yapılanları sade dilde anlat (takma ad: /yh-yapilanlar tum ile aynı)
argument-hint: "[boş]"
---

Eski ad; yeni ad `/yh-yapilanlar tum`. `yh` skill'ini izle; `commands/yh-yapilanlar.md` adımlarını `tum` girdisiyle yürüt:

1. `yh yapilanlar --tum` çalıştır (`rapor/Tüm yapılanlar.md`, `<!-- yh:olgu -->` bloğu koddan; elle değiştirme).
2. Notu parça parça oku; `<!-- yh:sade -->` bloğunu yaz: ne yapıldı, neden, ne kazandırdı. Sade bölüm kuralları: madde kodu yok,
   dosya yolu yok, Fonksiyon / komut adı yok, terim `Sözlük.md`'deki gibi.
3. Denetle: `python3 yh.py yapilanlar --tum --denetle`; temiz çıkana kadar yinele.
4. Kişiye en çok 5 satır özet ver. Sonuna ekle: "Bundan sonra `/yh-yapilanlar tum` yaz."
