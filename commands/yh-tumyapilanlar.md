---
description: Yol haritası — başından beri yapılanların tamamını sade dilde anlat (ne yapıldı, neden, ne kazandırdı)
argument-hint: "[boş]"
---

`yh` skill'ini izle. Amaç: kod bilmeyen biri projenin başından beri neler yapıldığını ve hangi amaçla ilerlediğini anlasın.

1. `yh yapilanlar --tum` çalıştır. Olgu dökümünü yazar: `rapor/Tüm yapılanlar.md`, `<!-- yh:olgu -->` bloğu (koddan; elle değiştirme).
2. O notu oku; büyükse önce `grep -n`, sonra en çok 60 satırlık parçalar. Amaçlar için gerekirse `yh goster <ID>`.
3. `<!-- yh:sade -->` bloğunu yaz (yalnız bu blok). Amaca göre grupla; her amaç için:
   - **Ne yapıldı:** bir iki cümle.
   - **Neden:** hangi sorunu ya da isteği çözüyor.
   - **Ne kazandırdı:** kişi artık ne yapabiliyor, neyi görüyor.
   Büyük amaçları bir paragrafta topla; tek tek madde sayma. Kapanmayan, askıda ve iptal olanlar ayrı kısa bölümde.
4. **Sade bölüm kuralları (denetlenir):**
   - Madde kodu yok (`MOT-GOR-4d`, `K-0058` gibi).
   - Dosya yolu yok (`motor/…`, `*.py`, `*.md`, eğik çizgili yol).
   - Fonksiyon / komut adı yok (`topla()`, `yh bitti` gibi).
   - Terim `Sözlük.md`'deki tanımla kullanılır; sözlükte olmayan teknik terim yerine düz söz yazılır.
5. Yazdıktan sonra denetle: `py -3.12 yh.py yapilanlar --tum --denetle`. İhlalleri düzeltip temiz çıkana kadar yinele.
6. Kişiye en çok 5 satır özet ver ve notun yolunu söyle.
