---
tur: karar
id: K-0277
kapsam: madde
kaynak: kisi
tarih: 2026-12-04
dugum: yay-her-16a
---
# K-0277 YAY-HER-16a: tetik kümeleri, ölçüm betiği ve rapor hazır; ama ölçüm gerçek Claude çağırıyor (ağ + jeton, 187 kısa çağrı) ve ajanın bu çağrısı izin denetimine takıldı. Ölçümü nasıl koşalım?

- Soru: YAY-HER-16a: tetik kümeleri, ölçüm betiği ve rapor hazır; ama ölçüm gerçek Claude çağırıyor (ağ + jeton, 187 kısa çağrı) ve ajanın bu çağrısı izin denetimine takıldı. Ölçümü nasıl koşalım?
- Cevap: Ben koşarım: py -3.12 tests/e2e/tetik_olc.py (3 tekrar, 187 çağrı); rapor dolunca madde kapansın (panelden, 2026-12-04)
- Seçenekler: Ben koşarım: py -3.12 tests/e2e/tetik_olc.py (3 tekrar, 187 çağrı); rapor dolunca madde kapansın | Ben ucuz koşarım: --tekrar 1 (63 çağrı); ilk ölçüm bu sayılsın | Ajan koşsun: claude -p için izin kuralı ekleyeceğim

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-16a|YAY-HER-16a]]
<!-- /yh:baglar -->
