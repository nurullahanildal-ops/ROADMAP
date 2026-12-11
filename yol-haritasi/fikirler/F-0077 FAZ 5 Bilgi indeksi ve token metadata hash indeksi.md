---
tur: fikir
id: F-0077
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
boyut: L
oncelik: hemen
merdiven: 5
dogrulandi: hayir
maddeler: eko-idx-1, eko-idx-1a, eko-idx-1b, eko-idx-2, eko-idx-2a, eko-idx-2b, eko-idx-2c, eko-idx-2d, eko-idx-3, eko-idx-3a, eko-idx-3b, eko-idx-4, eko-idx-4a, eko-idx-5, eko-idx-5a
ilerleme: 15/15
uygulandi: 2026-12-11
---
# F-0077 FAZ 5 Bilgi indeksi ve token: metadata hash indeksi, katmanlı bağlam, okuma ölçümü

## Amaç

Değişim algılayan, katmanlı, deterministik indeks; gereksiz okumayı ölçüp azaltmak

## Kabul

- İkinci tarama yalnız değişen dosyayı okur (test).
- `yh eko baglam` ve `yh eko hata` gerekli dosya listesini verir; tam içerik yalnız katman 4'te.
- Taban (indekssiz) ve yeni ölçüm aynı 3 görevde karşılaştırılmış; okunan bayt / token farkı raporda.

## Boyut gerekçesi

L: okuma ölçümü, sqlite indeks (artımlı, import ve sembol haritası), katmanlı bağlam ve hata bağlamı, büyük ağaç testi, karşılaştırma raporu.

## İç tarama

- `olcum.py` ve `yh katman` (proje / modül katmanı): ölçüm ve katman tabanı.
- context-mode `ctx_stats`: oturum içi okuma ölçümüyle karşılaştırma kaynağı.
- YAY-HER-13: aynı ölçüm yöntemi (ilgili, bağımlılık değil).
- `dosya_tahmin.py`: madde → dosya tahmini; indeks bunu besleyebilir.
- F-0072 envanteri: dışlama listesi ortak.

## Dış tarama

Yıldız ve tarih ağdan doğrulanmadı (`[arastirma] ag = sor`); `yh fikir dogrula F-0077 --ag izinli` ile denetlenir.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| universal-ctags/ctags | ? | ? | GPL-2.0 | C | 1 | reddet | ikili kurulum ister; GPL |
| tree-sitter/tree-sitter | ? | ? | MIT | Rust | 1 | reddet | dil başına gramer ve derlenmiş bağlama ister |
| sourcegraph/scip | ? | ? | Apache-2.0 | Go | 1 | reddet | dil başına ayrı indeksleyici ikilisi |
| facebook/watchman | ? | ? | MIT | C++ | 1 | reddet | sürekli servis; git diff + mtime yetiyor |
| Aider-AI/aider | ? | ? | Apache-2.0 | Python | 2 | ilham | repo map: sembol grafiği + sıralama fikri |

## Sorgular

- `yh sor benzer "indeks"`, `"token"`, `"okuma ölçümü"`: YAY-HER-13 (ölçüm) ve `yh katman` bulundu; indeks işi yok.

## Seçilen yol

Yeni yapı, yalnız stdlib: sqlite3 metadata / hash indeksi (makineye özel, git dışı), Python `ast` ve regex ile import / sembol haritası, PostToolUse hook günlüğüyle okuma ölçümü. Vektör veritabanı ancak ölçüm yetersiz derse.

## Neden hazırı değil

Hazır araçların hepsi ikili, servis ya da dil başına kurulum ister (ctags, tree-sitter, scip, watchman); depo kuralı yalnız stdlib ve kurulum kişi onayı. Aider'in repo map fikri alınır, kodu değil.

## Lisans

Dış kod alınmaz; reddedilen araçların lisansları tabloda.

## Yapı taslağı

alan: EKO-IDX

- 1 Taban ölçüm
  - 1a Okuma ölçümü | sade: PostToolUse hook günlüğü (Read / Grep / Bash) → `_durum/eko/okuma.jsonl`: dosya, bayt, yaklaşık token, tekrar okuma; ctx_stats ile karşılaştırma | dosyalar: motor/yolharitasi/olcum.py, motor/yolharitasi/eko/okuma.py, tests/test_eko_okuma.py
  - 1b Taban | sade: indekssiz 3 gerçek oturum (YAY-HER-13 yöntemi) → rapor | sonra: 1a | dosyalar: yol-haritasi/rapor/
- 2 Metadata / hash indeksi
  - 2a İlk indeks | sade: sqlite3, ~/.yolharitasi/onbellek/eko-indeks.db (git dışı); yol, ad, uzantı, boyut, mtime, sha256 (yalnız değişince), git durumu, büyük dosya; dışlama FAZ 0 ile ortak | dosyalar: motor/yolharitasi/eko/indeks.py, tests/test_eko_indeks.py
  - 2b Artımlı | sade: git diff --name-only + mtime / boyut; değişmeyen dosya okunmaz (test) | sonra: 2a | dosyalar: motor/yolharitasi/eko/indeks.py, tests/test_eko_indeks.py
  - 2c Modül ve import haritası | sade: Python ast, JS import / require, toml / json referansları → grafik kenarı | sonra: 2b | dosyalar: motor/yolharitasi/eko/indeks.py, tests/test_eko_indeks.py
  - 2d Sembol indeksi | sade: ast def / class, JS function / class; `yh eko ara` | sonra: 2c | dosyalar: motor/yolharitasi/eko/indeks.py, motor/yolharitasi/cli.py, tests/test_eko_indeks.py
- 3 Katmanlı bağlam | sonra: 2
  - 3a 0–4 katman | sade: `yh eko baglam <soru> [--katman N]`; 0 ekosistem, 1 proje, 2 modül, 3 dosya / sembol, 4 tam içerik | dosyalar: motor/yolharitasi/eko/baglam.py, motor/yolharitasi/katman.py, tests/test_eko_baglam.py
  - 3b Hata bağlamı | sade: `yh eko hata "<iz>"`: proje → modül → dosya → etkilenen → karar / belge; yalnız gereken dosyalar | sonra: 3a | dosyalar: motor/yolharitasi/eko/baglam.py, motor/yolharitasi/cli.py, tests/test_eko_baglam.py
- 4 Büyük ağaç ve uç durum testleri | sonra: 2
  - 4a 100k dosya | sade: ilk ve artımlı süre; Windows yol uç durumları | dosyalar: tests/test_eko_indeks_buyuk.py
- 5 Tasarruf karşılaştırması | sonra: 1, 3
  - 5a Gerçek karşılaştırma | sade: aynı 3 görev indeksle; okunan bayt / token farkı; vektör DB kararı ancak ölçümle | dosyalar: yol-haritasi/rapor/

## Etki

Büyük yarım projelerde token tasarrufu ölçülerek kanıtlanır. İndeks git dışı ve makineye özel; iki makine kendi indeksini kurar. Dağılım: 1–3 ve 5 masaüstü, 4 laptop.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-1a|EKO-IDX-1a]], [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-1b|EKO-IDX-1b]], [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-1|EKO-IDX-1]], [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-2a|EKO-IDX-2a]], [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-2b|EKO-IDX-2b]], [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-2c|EKO-IDX-2c]], [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-2d|EKO-IDX-2d]], [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-2|EKO-IDX-2]], [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-3a|EKO-IDX-3a]], [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-3b|EKO-IDX-3b]], [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-3|EKO-IDX-3]], [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-4a|EKO-IDX-4a]], [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-4|EKO-IDX-4]], [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-5a|EKO-IDX-5a]], [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-5|EKO-IDX-5]]
<!-- /yh:baglar -->
