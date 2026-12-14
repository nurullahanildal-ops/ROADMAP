---
etiket: surec
kapsam: süreç
kalip: ret|kanıttaki dosya oto commit'e girmiyor: ; maddeye ekle (yh ayarla dosyalar "<yol>" --neden "…") ya da
---
# Tekrar eden ret: kanıttaki dosya oto commit'e girmiyor: ; maddeye e

- Tarih: 2026-12-08

## Belirti
[soylendi] 3 kez: kanıttaki dosya oto commit'e girmiyor: ; maddeye ekle (yh ayarla dosyalar "<yol>" --neden "…") ya da (ilk 2026-12-04, son 2026-12-08). Örnek maddeler: mot-bas-127, eko-git-29, mot-kos-129

## Sebep
[soylendi] Kaynak dosya Edit/Write yerine Bash betiğiyle yazılınca sürücünün yazı kaydına girmiyor; kanıttaki dosya oto commit dışında sayılıyor.

## Çözüm
[soylendi] İşçi kaynak ve test dosyalarını Edit/Write aracıyla yazar; betikle yazdıysa kapanıştan önce dosyaya Edit ile dokunur.

