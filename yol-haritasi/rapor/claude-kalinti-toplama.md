# Claude kalıntıları: tek klasöre toplama planı (EKO-DSK-8b)

Tarih: 2026-12-09. Salt okur tarama; hiçbir dosya taşınmadı, silinmedi.

## Tarama sonucu (C:\Projeler altı + ~/.claude)

| Proje | Tür | Adet | Boyut | Bağımlı (adı bir yerde geçiyor) |
|---|---|---|---|---|
| .claude | ekran görüntüsü | 1 | 228 KB | 0 |
| yh-cikti | log | 7 | 453 KB | 4 |
| yol-haritasi | log | 1 | 66 KB | 1 |

Toplam 9 aday, 747 KB. Okunamayan yok. 5 aday "dikkat": adı başka dosyada geçiyor, toplanmadan önce o başvuru çözülmeli.
4 aday "toplanir" (bağımlılığı yok).

## Hedef düzen

`C:\VAREZ\80-gecici\claude-kalinti\<proje>\` (F-0087, R-104 düzeni). **Bu makinede `C:\VAREZ` yok**; klasör kurulumu kişi kararıdır
(kök yerleşimi 9a'da önerilecek). Yoksa toplama başlamaz.

## Toplama kuralı (uygulanınca)

1. Yalnız karar = `toplanir` olanlar taşınır; `dikkat` olanlar önce başvurusu düzeltilip yeniden taranır.
2. Taşıma: aynı disk, yeniden adlandırma (kopya + silme yok); önce manifest (yol, boyut, sha256, değişim zamanı) yazılır.
3. Taşıma sonrası hash yeniden doğrulanır; tutmazsa geri taşınır.
4. Silme yok: klasör ancak kişi onayıyla boşaltılır. Geri alma: manifestteki eski yola taşı.
5. Git'in izlediği dosya kalıntı sayılmaz (8a bunu zaten eler).

## Üreten araca kalıcı çıktı yolu önerisi

- Playwright / tarayıcı aracı: çıktı klasörünü proje köküne değil `C:\VAREZ\80-gecici\claude-kalinti\<proje>\` altına yönelt
  (araç ayarındaki çıktı klasörü).
- Test ve koşu logları: proje içinde `.gitignore`'lı tek bir `cikti/` klasörü; toplama onu tarar.
- `~/.claude` ekran görüntüleri: elle taşıma gerekmez; taramada görünür, onayla toplanır.

## Kapanmayan kısım

Gerçek taşıma yapılmadı: hedef klasör yok ve taşıma kişi onayı ister. Taşıyıcı kod (manifestli toplama) henüz yazılmadı;
8a taraması + `tasima` manifest işlevleri üstüne eklenecek.
