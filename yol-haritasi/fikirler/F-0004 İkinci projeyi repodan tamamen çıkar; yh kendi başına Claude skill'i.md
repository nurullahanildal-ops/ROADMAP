---
tur: fikir
id: F-0004
durum: yerlesti
kaynak: kisi
tarih: 2026-11-26
boyut: L
merdiven: 2
dogrulandi: evet
maddeler: yay-her-2, yay-her-2a, yay-her-2b, yay-her-2c, yay-her-2d, yay-her-2e, yay-her-2f, yay-her-2g, yay-her-2h, yay-her-3
ilerleme: 10/10
uygulandi: 2026-11-27
---
# F-0004 İkinci projeyi repodan tamamen çıkar; yh kendi başına Claude skill'i

## Amaç

Repo kendi başına bir Claude skill'i: İkinci projenin adı, pilotu, ölçümü, kodu hiçbir dosyada yok; ürün amacı (yeni proje / yarım proje rehberi) belgelere yazılı

Ürün amacı (kişi, 2026-11-26): kişi yeni bir projeye başlarken ya da yarım projede kaybolmuşken ona yol gösterir. Doğru planı kurar,
doğru analizi yapar, doğru soruyu sorar; dosyaları düzenler; projenin ana haritasını gösterir; kişi uyurken plan ilerler (gece
sürücüsü). Bir konuda ayrıntılı plan çıkarır, benzerlerini bularak proje mimarisine yardım eder. Büyük yarım projelerde yol
gösterir ve token tasarrufu sağlar. Projeyle ilgili araştırma yaparak fikri geliştirir.

## Kabul

- `git grep -i <ikinci proje adı>` bu depoda 0 sonuç; bekçi testi bunu her test turunda denetler (test).
- Pilot proje kategorisi ve PIL-VZ alanı haritada yok; `yh dogrula` 0 hata.
- `docs/PILOT.md` ve TASARIM'daki ikinci projeye özgü bölümler öteki projeye taşındı (orada yoksa), buradan silindi (K-0019).
- Harita, kararlar, dersler, fikirler ikinci proje olmadan hâliyle örnek olarak repoda kalır (K-0020).
- Ürün amacı `00 Proje Tanıtımı`, TASARIM §0 ve README'de aynı cümlelerle yazılı.
- İkinci proje yh'yi kullanmaya devam eder: İkinci projeye özgü kod yerel bağlayıcı olarak ikinci proje tarafında durur, ikinci projede `/yh` çalışır.
- Yetenek bitince yeni repo temiz tek commitle açılır; aynı sürüm ikinci projeye de temiz commitle kurulur (K-0018).

## Boyut gerekçesi

L: 9 dosya + harita kasasının tamamı (147 geçiş), iki depoya dokunur (ikinci projeye taşıma), CLAUDE.md korunan yol, olay günlüğü temizliği
motorun okumasını bozmamalı.

## İç tarama

- `yh sor benzer`: benzer kayıt yok. Kısmen örtüşen: YAY-HER-1b (ayrı yayın paketi), YAY-HER-1c (ikinci proje adaptörü motordan çıkar),
  YAY-HER-1d (gizlilik denetimi).
- İkinci proje geçen dosyalar (yol-haritasi/ dışında): `.yolharitasi.toml` (PIL kategorisi), `CLAUDE.md`, `docs/PILOT.md`,
  `docs/TASARIM.md`, `docs/YAYIN-METNI.md`, `motor/yolharitasi/dosya.py` (ikinci proje adaptörü), `motor/yolharitasi/saglik.py`
  (`TASINACAK sabiti`), `tests/test_cizim.py`, `tests/test_ice.py`.
- Kasa içinde: Pilot proje alanı ve kategorisi, Roadmap, SIMDI, Bitiş, Harita.canvas (üretilir), Sözlük, hafıza, fikirler, `_durum`
  (olay günlüğü, devir).
- öteki projede: plan dosyası yalnız işaretçi, ilerleme defteri,
  `docs/yol-haritasi/` kendi haritası. `PILOT.md` içeriği (köken istek, ölçümler, kurulum promptu) orada yok: taşınır.
- Git geçmişi: bütün commitlerin yazarı ikinci proje sahibi. Bu depo geliştirme deposu olarak kalır; geçmiş yeniden yazılmaz (K-0018).

## Dış tarama

Merdiven 1–2. basamakta durdu: iş mevcut yapının temizliği; yeni yapı ve dış bağımlılık yok, hazır araç gerekmez (`git grep`).

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- Yerel: `git grep -il <ikinci proje adı>`, `yh sor benzer`, öteki projede salt okuma `git grep -il "yol-haritasi\|yolharitasi"`. Ağ yok.

## Seçilen yol

Mevcut dosyalar temizlenir; ikinci projeye özgü içerik ikinci projeye taşınır, ikinci projeye özgü kod yerel bağlayıcıya (ikinci proje tarafı) gider. Bekçi
testi geri dönüşü engeller. Yeni temiz repo yetenek bitince açılır (YAY-HER-1m ile birlikte).

## Neden hazırı değil

Hazır araç gereken bir iş değil; temizlik ve taşıma.

## Lisans

Yeni bağımlılık yok. Proje lisansı MIT (K-0021).

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · dependsOn / kilometre / efor -->

alan: YAY-HER
- 2 ikinci projeyi repodan tamamen çıkar; yh kendi başına Claude skill'i (F-0004)
  - 2a Ürün amacı: 00 Proje Tanıtımı, TASARIM §0 ve README taslağı kişinin amaç cümleleriyle (yeni proje, yarım proje, doğru plan / analiz / soru, dosya düzeni, ana harita, gece ilerleme, ayrıntılı plan + benzer mimari, token tasarrufu, araştırmayla fikir)
  - 2b Pilot belgesi ikinci projeye: docs/PILOT.md içeriği öteki projenin planına taşınır, buradan silinir (K-0019; ikinci projeye yazma bu karara dayanır)
  - 2c TASARIM'dan ikinci proje: §1, §13, §17, §24 ve öteki ikinci proje geçişleri genel anlatıma çevrilir; ikinci projeye özgü ölçüm ve adımlar 2b ile ikinci projeye gider
  - 2d Pilot proje dalı haritadan çıkar: PIL kategorisi ve PIL-VZ alanı silinir; ikinci projenin kendi haritasında yoksa maddeler oraya taşınır; pil-vz bağımlılıkları temizlenir
  - 2e Kasa temizliği: kararlar, dersler, fikirler, Sözlük, devir ve olay günlüğünde ikinci proje geçişleri genel ada; motor günlüğü yine okur (test); kasa örnek olarak kalır (K-0020)
  - 2f Testler ve ayar: test_cizim, test_ice fixture'ları genel ad; .yolharitasi.toml PIL kategorisi çıkar; YAYIN-METNI temiz
  - 2g CLAUDE.md (korunan yol): "İlk pilot ikinci proje" satırı çıkar, amaç cümlesi girer; kişi onayıyla
  - 2h Bekçi testi: depoda ikinci proje sözcüğü 0 (test); YAY-HER-1c bitince açılır
- 3 Yeni temiz repo (K-0018): yetenek bitince tek temiz commit; aynı sürüm ikinci projeye temiz commitle kurulur, ikinci proje `/yh` ile sürer

## Etki

- YAY-HER-1b (ayrı yayın paketi) bu fikirle değişir: repo kendisi skill, yeni repo 3. madde. 1b iptal.
- YAY-HER-1c ve 1d sürer; 2h bekçi testi 1c'ye bağlı.
- YAY-HER-1 `dependsOn: pil-vz-1` 2d ile kalkar.
- öteki proje deposuna yazma olur (2b, 2d): K-0019 kararı izin; commit ve push yine kişinin.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-2a|YAY-HER-2a]], [[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-2b|YAY-HER-2b]], [[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-2c|YAY-HER-2c]], [[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-2d|YAY-HER-2d]], [[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-2e|YAY-HER-2e]], [[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-2f|YAY-HER-2f]], [[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-2g|YAY-HER-2g]], [[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-2h|YAY-HER-2h]], [[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-2|YAY-HER-2]], [[Herkese açık sürüm 3 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-3|YAY-HER-3]], [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-14|YAY-HER-14]], [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-9|MOT-SRG-9]]
<!-- /yh:baglar -->
