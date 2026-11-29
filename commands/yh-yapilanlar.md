---
description: Yol haritası — yapılanları sade dilde anlat: ne yapıldı, neden, ne kazandırdı (boş = son koşu, tum = başından beri)
argument-hint: "[boş = son koşu | tum]"
---

Girdi: `$ARGUMENTS`. `tum` ise başından beri yapılanların tamamı: `yh yapilanlar --tum`, not `rapor/Tüm yapılanlar.md`, `--tum --denetle`;
büyük notu `grep -n` ve en çok 60 satırlık parçalarla oku, büyük amaçları bir paragrafta topla. Boşsa son koşu.

`yh` skill'ini izle. Amaç: kod bilmeyen biri de son koşuda ne yapıldığını ve maddelerin hangi amaçla ilerlediğini anlasın.

1. `yh yapilanlar` çalıştır. Olgu dökümünü yazar: `rapor/Yapılanlar.md`, `<!-- yh:olgu -->` bloğu (koddan; elle değiştirme).
2. O notu oku (en çok 80 satır). Maddelerin amacı için gerekirse `yh goster <ID>`.
3. `<!-- yh:sade -->` bloğunu yaz (yalnız bu blok; olgu bloğuna dokunma). Her amaç için kısa bir paragraf ya da 2-4 madde:
   - **Ne yapıldı:** bir cümle.
   - **Neden:** hangi sorunu ya da isteği çözüyor.
   - **Ne kazandırdı:** kişi artık ne yapabiliyor, neyi görüyor.
   - Kapanmayan, askıda ve iptal olanlar da sade söylenir: ne kaldı, neden.
4. **Sade bölüm kuralları (denetlenir):**
   - Madde kodu yok (`MOT-GOR-4d`, `K-0058` gibi).
   - Dosya yolu yok (`motor/…`, `*.py`, `*.md`, eğik çizgili yol).
   - Fonksiyon / komut adı yok (`topla()`, `yh bitti` gibi).
   - Terim `Sözlük.md`'deki tanımla kullanılır; sözlükte olmayan teknik terim yerine düz söz yazılır.
   - Kısa cümle; "bu sayede" ile sonucu söyle.
5. Yazdıktan sonra denetle: `python3 yh.py yapilanlar --denetle`. İhlal satırlarını düzeltip yeniden çalıştır; temiz çıkana kadar.
6. Kişiye en çok 5 satır özet ver ve notun yolunu söyle.
