# EKO-IDX-5a: indeksli yineleme hazırlığı (2026-12-11)

Durum: **üç oturum yinelendi ve ölçüldü** (EKO-IDX-8, aşağıda «Yineleme sonucu»). Vektör DB kararı yok (EKO-IDX-5a).

## Neden

Madde aynı üç görevin indeksle yinelenmesini istiyor. Bunun için üç yeni oturum gerekir; maddeyi yürüten alt ajan oturum
başlatamaz. Karar K-0903: üç iş yeni oturumlarda gerçekten tekrarlanır, ölçüm bitene kadar madde açık kalır. Eski okuma
çağrılarından benzetim üretilmez.

## Yineleme

| görev | başlangıç commit'i | taban okuma çağrısı | taban okuma baytı |
|---|---|---|---|
| EKO-IDX-2a | `0736ee33` | 9 | 29493 |
| EKO-VRZ-1a | `4ba66923` | 12 | 43500 |
| EKO-VRZ-3a | `fc9994d5` | 15 | 36927 |

- Her görev: başlangıç commit'inde ayrı kopya, `claude-sonnet-5-5`, aynı görev metni, tek oturum.
- Eski commit'lerde indeks kodu yok ya da eksik: indeks komutu güncel `motor/` ile, `--kok` eski kopyayı göstererek koşulur.
- Görev metnine eklenecek tek fark: okumadan önce `yh eko ara <sembol>` ile yer bul.
- Oturum indeksi hiç çağırmadıysa ölçüm sayılmaz.
- Ölçüm: tabandaki yöntem (`eko-idx-1b-taban.md`, «Yöntem»); aynı sütunlar.

## Okuma sınırı

Görev başına tek oturum: küçük farklar sonuç sayılmaz.

## Görev metni ve başlatma (EKO-IDX-8)

- Görev metni: tabandaki oturum kaydının ilk kullanıcı iletisi (`~/.claude/projects/c--Projeler-yol-haritasi/<oturum>*.jsonl`;
  oturumlar `eko-idx-1b-taban.json` içinde). Üç kayıt da 2026-12-11'de yerindeydi.
- **Dikkat:** metinlerdeki kök `C:\Projeler\yol-haritasi`. Başlatmadan önce hem `kök:` satırı hem `--kok` değeri eski kopyanın
  yoluyla değiştirilir; yoksa oturum o yoldaki depoya yazar.
- Her kopya depodan ayrı klasöre açılır (`git worktree add <klasör> <commit>`), oturum o klasörde başlatılır.
- Oturumları işçi başlatamaz (alt ajan sözleşmesi); kişi ya da sürücü başlatır. 2026-12-11'de sürücü başlattı (EKO-IDX-10).

## Sürücü komutu (EKO-IDX-9)

```
yh eko yinele yol-haritasi/rapor/eko-idx-1b-taban.json yol-haritasi/rapor/eko-idx-5a-hazirlik.md [--gorev <ad>] [--kuru]
```

- Yukarıdaki başlatma adımlarını kendisi yapar: görev metni, ayrı kopya (geçici klasör `yh-yineleme/`), kök değişimi,
  indeks cümlesi. Oturumda git aktarımı kapalıdır. Kopyalar silinmez (`git worktree remove`).
- Sonuç: `_durum/eko/yineleme.jsonl` (oturum kimliği, dönüş kodu, indeks çağrısı sayısı). Ölçümü yapmaz (EKO-IDX-5a).
- `--kuru` 2026-12-11'de üç görevi doğruladı; gerçek oturum başlatılmadı (token harcar).
- Sınır: kopyanın yolu tabandakinden farklı; üst klasör `CLAUDE.md` zinciri aynı olmayabilir, girdi toplamı birebir kıyaslanmaz.
- EKO-IDX-10: EKO-IDX-8 maddesindeki `surucu::` alanıyla koşu sürücüsü bu komutu işçiden önce kendisi koşar; dönüşü 0 ve
  isteme indeks satırı girmiş görev yeniden başlatılmaz (EKO-IDX-12).

## Yineleme sonucu (EKO-IDX-8, 2026-12-11)

Sürücü (`yh eko yinele`) üç oturumu başlattı; üçü de dönüş 0, model `claude-sonnet-5-5`, her biri indeksi bir kez çağırdı
(`_durum/eko/yineleme.jsonl`). Ölçüm tabanla aynı yöntem: oturum kaydındaki `tool_result` içeriği `eko/okuma.py`
(`kayit`, `ozet`) ile, oturum toplamı `usage`'dan, gerçek token `olcum.gercek_token` ile. Yöntem önce taban oturumlarında
koşuldu ve taban tablosunu birebir verdi (36 çağrı, 109920 bayt, 1292542 girdi).

| görev | oturum | okuma çağrısı | okuma baytı | tahmini token | tekrar | tur | girdi toplam | cache okuma | çıktı |
|---|---|---|---|---|---|---|---|---|---|
| EKO-IDX-2a | `bc2bd3c1` | 10 | 32062 | 9161 | 0 | 10 | 378226 | 335347 | 11754 |
| EKO-VRZ-1a | `4ceb5aba` | 16 | 44159 | 12617 | 0 | 16 | 726833 | 677999 | 9680 |
| EKO-VRZ-3a | `1feb0c68` | 9 | 28178 | 8051 | 0 | 9 | 333380 | 292864 | 10934 |
| **toplam** | | **35** | **104399** | **29829** | **0** | **35** | **1438439** | **1306210** | **32368** |
| taban toplam | | 36 | 109920 | 31407 | 0 | 34 | 1292542 | 1167792 | 26665 |

Gerçek token örneği: 18 çağrı, 47251 bayt, 26833 token (taban: 17 çağrı, 44475 bayt, 23535 token).

Okuma: toplam −1 çağrı, −5521 bayt (−%5). Oturum girdi toplamı +%11, çıktı +%21. Görev başına dağılım büyük
(EKO-VRZ-3a okuma −%24, EKO-VRZ-1a girdi +%69): tek oturumda bu fark dalgalanmadan ayrılmaz.

Gözlemler:

- İndeks her oturumda yalnız bir kez, başka komutlarla aynı Bash çağrısında kullanıldı; sonraki okumalar yine `grep` / `sed`.
  EKO-IDX-2a'da sonuç «eşleşen sembol yok» (eski kopyada indeks boş ya da sembol yok): indeksin okumayı yönlendirdiği görülmedi.
- Üç oturum da işi yaptı, testleri geçti ama madde kapatılamadı (eski kopyada FAZ 4 kapısı). Taban oturumlarının
  kapanışı bu ölçümde karşılaştırılmadı; kapanış adımları farklıysa kıyas birebir değildir.
- İndeks sonucunun eski kopyayı mı, ortak indeks kökündeki güncel depoyu mu yansıttığı denetlenmedi
  (`[eko] indeks_koku` ortak).

Sonuç: bu ölçümde indeks okumayı belirgin azaltmadı (−%5, okuma sınırı içinde). Vektör DB kararı EKO-IDX-5a'nın işi.

## İndeks satırlı yeniden ölçüm (EKO-IDX-12, 2026-12-11)

Durum: **üç oturum indeks satırlı istemle koştu (EKO-IDX-12b) ve ölçüldü (EKO-IDX-12c).**

- Yineleme istemi artık eski kopyanın indeks satırlarını (`indeks: dosya · sembol satır aralığı`) doğrudan içerir (testli).
- Görevin dosyaları başlangıç commit'inde yoksa görev başlığıyla aranır; hiç satır çıkmazsa oturum başlatılmaz.
- Üç gerçek görevde (eski commit arşivinde denendi) satır çıktı. Sınır: EKO-IDX-2a ve EKO-VRZ-3a satırları başlıkla aramadan
  gelen ilgisiz test dosyaları; okumayı azaltması beklenmemeli.
- Düzeltme: «Yineleme sonucu» tablosundaki oturum kimlikleri başlangıç commit'inin üstüne yazıyordu, sürücü yeniden koşamıyordu.
- Eski kayıtlarda `indeks_satiri` yok: sürücü üç görevi yeniden başlatır. Bunun için EKO-IDX-12 maddesine
  EKO-IDX-8'deki `surucu::` alanı eklendi (2026-12-11); oturumlar sürücünün sonraki turunda koşar.

### Koşu (EKO-IDX-12b, 2026-12-11)

Sürücü `eko yinele`yi commit'li kodla (`1a0f3ae4`) koştu. Kayıt: `yol-haritasi/_durum/eko/yineleme.jsonl` (son üç satır).

| görev | başlangıç commit'i | oturum | dönüş | indeks satırı | indeks çağrısı |
|---|---|---|---|---|---|
| EKO-IDX-2a | `0736ee33` | `7566bcf6` | 0 | 2 | 0 |
| EKO-VRZ-1a | `4ba66923` | `da067eab` | 0 | 3 | 0 |
| EKO-VRZ-3a | `fc9994d5` | `adef5e41` | 0 | 3 | 0 |

Üçü de `claude-sonnet-5-5`, ölçüme sayılır. Oturumlar `eko ara` çağırmadı; indeks bilgisi yalnız istemdeki satırlardan geldi.

### Ölçüm tablosu (EKO-IDX-12c, 2026-12-19)

Yöntem taban ve EKO-IDX-8 ile birebir aynı (`eko/okuma.py`, `usage`, `olcum.gercek_token`); aynı yöntem önce taban oturumlarında koşuldu ve taban tablosunu birebir doğruladı (36 çağrı, 109920 bayt, 1292542 girdi).

| görev | oturum | okuma çağrısı | okuma baytı | tahmini token | tekrar | tur | girdi toplam | cache okuma | çıktı |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EKO-IDX-2a | `7566bcf6` | 10 | 24356 | 6959 | 0 | 10 | 345753 | 308639 | 10031 |
| EKO-VRZ-1a | `da067eab` | 19 | 48829 | 13951 | 0 | 19 | 913897 | 860871 | 10044 |
| EKO-VRZ-3a | `adef5e41` | 7 | 27974 | 7993 | 0 | 8 | 257760 | 223051 | 6171 |
| **toplam** | | **36** | **101159** | **28903** | **0** | **37** | **1517410** | **1392561** | **26246** |
| taban toplam | | 36 | 109920 | 31407 | 0 | 34 | 1292542 | 1167792 | 26665 |

### Taban ile yüzde fark (`EKO-IDX-12b` − taban)

| görev | okuma çağrısı | okuma baytı | tahmini token | girdi toplam | çıktı |
|---|---:|---:|---:|---:|---:|
| EKO-IDX-2a | 9 → 10 (+1, +%11,1) | 29493 → 24356 (−%17,4) | 8427 → 6959 (−%17,4) | 340256 → 345753 (+%1,6) | 8744 → 10031 (+%14,7) |
| EKO-VRZ-1a | 12 → 19 (+7, +%58,3) | 43500 → 48829 (+%12,3) | 12429 → 13951 (+%12,2) | 429332 → 913897 (+%112,9) | 6536 → 10044 (+%53,7) |
| EKO-VRZ-3a | 15 → 7 (−8, −%53,3) | 36927 → 27974 (−%24,2) | 10551 → 7993 (−%24,2) | 522954 → 257760 (−%50,7) | 11385 → 6171 (−%45,8) |
| **toplam** | **36 → 36 (%0,0)** | **109920 → 101159 (−%8,0)** | **31407 → 28903 (−%8,0)** | **1292542 → 1517410 (+%17,4)** | **26665 → 26246 (−%1,6)** |

Gerçek token örneği: 22 çağrı, 61970 bayt, 33273 token (taban: 17 çağrı, 44475 bayt, 23535 token).

Yorum: Okuma baytı ve tahmini token toplamda **−%8,0** düştü, çağrı sayısı aynı kaldı (**36 → 36**), çıktı **−%1,6** azaldı; ancak `EKO-VRZ-1a` oturumundaki 19 tur nedeniyle toplam girdi **+%17,4** arttı. Görev başına yön hâlâ tutarlı değil (`EKO-VRZ-3a` girdide −%50,7, `EKO-VRZ-1a` +%112,9); tek oturumluk ölçüm dalgalanmadan ayrılmaz. Vektör DB kararı değişmedi (**kurulmaz**, EKO-IDX-5a).

