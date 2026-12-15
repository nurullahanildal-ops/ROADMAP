---
etiket: surec
kapsam: süreç
kalip: sorun-hata|tam takım kırık: test düştü ( )
---
# Tekrar eden sorun: tam takım kırık: test düştü ( )

- Tarih: 2026-12-03

## Belirti
[soylendi] 3 kez: tam takım kırık: test düştü ( ) (ilk 2026-12-03, son 2026-12-03). Örnek maddeler: mot-kos-94, mot-srg-15b, mot-srg-13b

## Sebep
[soylendi] Madde kapanınca kod ile test aynı commit'e girmiyor: oto commit yalnız maddenin dosyalarını alıyor, eşi (test ya da kod) ağaçta kalıyor; HEAD kopyasında tam takım düşüyor, ağaçta geçiyor (S-0069, S-0071).

## Çözüm
[soylendi] Düşen testleri önce ağaçta, sonra yh kos onceki-test ile HEAD kopyasında koş; ağaçta geçiyorsa kod yazma, eksik eşi commit'le. Kalıcı çözüm: kanıttaki dosya: satırı commit'te yoksa kapanışı durduran kapı.

