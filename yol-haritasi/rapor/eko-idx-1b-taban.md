# EKO-IDX-1b: indekssiz taban ölçümü (2026-12-11)

Üç gerçek koşu oturumu; hiçbirinde indeks kullanılmadı. Model `claude-sonnet-5-5`. Ham sayılar: `eko-idx-1b-taban.json`.
EKO-IDX-5a aynı üç görevi indeksle yineler ve bu tabloyla karşılaştırır.

## Yöntem

- Kaynak: oturum kaydı (`<oturum>.jsonl`).
- Okuma baytı: Read / Grep / Bash sonuçları, `eko/okuma.py` (`kayit`, `ozet`) ile. Aynı araç çağrısı bir kez sayılır.
- Gerçek token: `olcum.gercek_token` (YAY-HER-13 ile aynı yöntem). Yalnız tek araçlı, araya başka bağlam girmeyen
  çağrılar ölçülür; ötekiler tahmin edilmez.
- Oturum toplamı: her API iletisinin `usage` alanı bir kez (girdi = yeni + cache yazma + cache okuma).

## Görevler

| görev | oturum | başlangıç commit'i (yineleme için) |
|---|---|---|
| EKO-IDX-2a (ilk indeks) | `efb55ec0` | `0736ee33` |
| EKO-VRZ-1a (motor fikirleri) | `93fc748e` | `4ba66923` |
| EKO-VRZ-3a (tarayıcı) | `39bac8f4` | `fc9994d5` |

## Taban

| görev | okuma çağrısı | okuma baytı | tahmini token | tekrar | tur | girdi toplam | cache okuma | çıktı |
|---|---|---|---|---|---|---|---|---|
| EKO-IDX-2a | 9 | 29493 | 8427 | 0 | 10 | 340256 | 303045 | 8744 |
| EKO-VRZ-1a | 12 | 43500 | 12429 | 0 | 11 | 429332 | 386938 | 6536 |
| EKO-VRZ-3a | 15 | 36927 | 10551 | 0 | 13 | 522954 | 477809 | 11385 |
| **toplam** | **36** | **109920** | **31407** | **0** | **34** | **1292542** | **1167792** | **26665** |

Gerçek token örneği (oturum toplamı değil, ölçülebilen çağrılar):

| görev | örnek | bayt | token |
|---|---|---|---|
| EKO-IDX-2a | 6 | 21427 | 11449 |
| EKO-VRZ-1a | 7 | 17425 | 9304 |
| EKO-VRZ-3a | 4 | 5623 | 2782 |
| **toplam** | **17** | **44475** | **23535** |

## Sınırlar

- Okumanın çoğu Bash içinden (`grep`, `sed`): dosya bazında dağılım çıkmıyor, karşılaştırma toplam bayt üzerinden.
- Bash baytı test ve kapanış komutu çıktısını da içerir; saf dosya okuması değildir.
- `tekrar` yalnız birebir aynı çağrıyı sayar; aynı dosyanın başka komutla yeniden okunması görünmez.
- Gerçek ölçümde bayt başına token (~0,53) `tahmin_token` oranından (~0,29) yüksek: iki sütun karıştırılmaz.
- Görev başına tek oturum; oturum arası dalgalanma ölçülmedi. Küçük farklar sonuç sayılmamalı.
