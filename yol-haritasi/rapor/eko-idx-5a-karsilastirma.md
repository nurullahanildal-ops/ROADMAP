# EKO-IDX-5a: indeksli ve indekssiz karşılaştırma (2026-12-11)

Aynı üç görev, aynı model (`claude-sonnet-5-5`), aynı başlangıç commit'i. Taban: `eko-idx-1b-taban.md` (indeks yok).
Yineleme: `eko-idx-5a-hazirlik.md` «Yineleme sonucu» (indeks var, EKO-IDX-8). Ham kayıt: `_durum/eko/yineleme.jsonl`.
Yöntem iki tarafta aynı; önce taban oturumlarında koşulup taban tablosunu birebir verdi.

## Görev başına fark (yineleme − taban)

| görev | okuma çağrısı | okuma baytı | girdi toplam | çıktı |
|---|---|---|---|---|
| EKO-IDX-2a | 9 → 10 (+1) | 29493 → 32062 (+%9) | 340256 → 378226 (+%11) | 8744 → 11754 (+%34) |
| EKO-VRZ-1a | 12 → 16 (+4) | 43500 → 44159 (+%2) | 429332 → 726833 (+%69) | 6536 → 9680 (+%48) |
| EKO-VRZ-3a | 15 → 9 (−6) | 36927 → 28178 (−%24) | 522954 → 333380 (−%36) | 11385 → 10934 (−%4) |
| **toplam** | **36 → 35 (−1)** | **109920 → 104399 (−%5)** | **1292542 → 1438439 (+%11)** | **26665 → 32368 (+%21)** |

Gerçek token örneği: 17 → 18 çağrı, 23535 → 26833 token.

## Okuma

- Okuma baytı toplamda −%5; görevlerden ikisinde arttı, birinde azaldı. Yön tutarlı değil.
- Oturum girdisi (asıl token maliyeti) toplamda +%11 arttı.
- Her oturum indeksi tek kez çağırdı; sonraki okumalar yine `grep` / `sed`. EKO-IDX-2a'da indeks «eşleşen sembol yok»
  döndü. EKO-VRZ-3a'da indeks 20+ «model» sembolü listeledi, görev dosyası (`eko/model.py`) zaten maddede yazılıydı.
- Görev başına tek oturum: −%24 ile +%69 arası dağılım, ortalama farktan çok büyük. Fark dalgalanmadan ayrılmıyor.

Sonuç: indeksin okumayı ya da tokeni azalttığına dair kanıt yok. Azalttığına dair kanıt da yok; ölçüm ikisini ayıramıyor.

## Vektör DB kararı

**Kurulmaz.** Gerekçe:

1. Ölçülen kazanç yok: deterministik indeks bile okumayı belirgin azaltmadı. Vektör arama aynı sorunu (ajanın nereyi
   okuyacağını bulma) daha pahalı çözer; ölçülmemiş bir kazanca kurulum, bağımlılık ve bakım bedeli ödenmez.
2. Darboğaz arama değil kullanım: ajanlar indeksi bir kez çağırıp `grep` / `sed`'e döndü. Okuma azalacaksa önce indeksin
   okuma akışına girmesi (paket, kanca, `önce oku` listesi) gerekir; arama tekniğini değiştirmek bunu çözmez.
3. Depo kısıtı: motor yalnız standart kitaplık (CLAUDE.md); vektör DB paket kurulumu ister, kişi onayı gerekir.

Yeniden açma koşulu: indeks okuma akışına girdikten sonra aynı yöntemle, görev başına en az üç oturumla ölçülür; okuma
baytı ve oturum girdisi ikisi birden belirgin azalır, buna karşın yer bulma hâlâ okumanın büyük payıysa vektör arama
yeniden değerlendirilir.

## Sınırlar

- Görev başına tek oturum; dalgalanma ölçülmedi.
- Yineleme oturumları maddeyi kapatamadı (eski kopyada FAZ 4 kapısı); kapanış adımları tabandan farklı olabilir.
- Kopya yolu tabandakinden farklı; üst klasör `CLAUDE.md` zinciri aynı değil, girdi toplamı birebir kıyaslanmaz.
- İndeks sonucunun eski kopyayı mı güncel depoyu mu yansıttığı belirlenemedi: EKO-VRZ-3a'da dönen satırlar iki sürümde de
  aynı (`devir.py:33`, `kos.py:289`, `haritaveri.py:897`, `vekil.py:69` denendi).
