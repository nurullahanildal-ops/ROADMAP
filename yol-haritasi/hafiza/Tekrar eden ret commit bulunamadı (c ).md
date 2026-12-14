---
etiket: surec
kalip: ret|commit bulunamadı (c:\ )
---
# Tekrar eden ret: commit bulunamadı (c:\ )

- Tarih: 2026-11-28

## Belirti
[soylendi] 3 kez: commit bulunamadı (c:\ ) (ilk 2026-11-27, son 2026-11-28). Örnek maddeler: yay-her-3, mot-hrt-13i

## Sebep
[soylendi] Kanıta hex görünümlü dizgi girdi: geçici dizin yolundaki oturum kimliği ya da commit'lenmemiş / başka depodaki SHA; kanit.denetle bunları bu depoda commit sanıp arar

## Çözüm
[soylendi] Kanıta yalnız bu depoda var olan commit SHA yaz; geçici dizin yolu ve commit'lenmemiş SHA yazma; dosyayı depo-göreli 'dosya: yol' ile ver

