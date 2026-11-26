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
---
# F-0004 VAREZ'i repodan tamamen çıkar; yh kendi başına Claude skill'i

## Amaç

Repo kendi başına bir Claude skill'i: VAREZ adı, pilotu, ölçümü, kodu hiçbir dosyada yok; ürün amacı (yeni proje / yarım proje rehberi) belgelere yazılı

Ürün amacı (kişi, 2026-11-26): kişi yeni bir projeye başlarken ya da yarım projede kaybolmuşken ona yol gösterir. Doğru planı kurar,
doğru analizi yapar, doğru soruyu sorar; dosyaları düzenler; projenin ana haritasını gösterir; kişi uyurken plan ilerler (gece
sürücüsü). Bir konuda ayrıntılı plan çıkarır, benzerlerini bularak proje mimarisine yardım eder. Büyük yarım projelerde yol
gösterir ve token tasarrufu sağlar. Projeyle ilgili araştırma yaparak fikri geliştirir.

## Kabul

- `git grep -i varez` bu depoda 0 sonuç; bekçi testi bunu her test turunda denetler (test).
- Pilot VAREZ kategorisi ve PIL-VZ alanı haritada yok; `yh dogrula` 0 hata.
- `docs/PILOT-VAREZ.md` ve TASARIM'daki VAREZ'e özgü bölümler VAREZ Şirket projesine taşındı (orada yoksa), buradan silindi (K-0019).
- Harita, kararlar, dersler, fikirler VAREZ'siz hâliyle örnek olarak repoda kalır (K-0020).
- Ürün amacı `00 Proje Tanıtımı`, TASARIM §0 ve README'de aynı cümlelerle yazılı.
- VAREZ yh'ı kullanmaya devam eder: VAREZ'e özgü kod yerel bağlayıcı olarak VAREZ tarafında durur, VAREZ'de `/yh` çalışır.
- Yetenek bitince yeni repo temiz tek commitle açılır; aynı sürüm VAREZ'e de temiz commitle kurulur (K-0018).

## Boyut gerekçesi

L: 9 dosya + harita kasasının tamamı (147 geçiş), iki depoya dokunur (VAREZ'e taşıma), CLAUDE.md korunan yol, olay günlüğü temizliği
motorun okumasını bozmamalı.

## İç tarama

- `yh sor benzer`: benzer kayıt yok. Kısmen örtüşen: YAY-HER-1b (ayrı yayın paketi), YAY-HER-1c (VAREZ adaptörü motordan çıkar),
  YAY-HER-1d (gizlilik denetimi).
- VAREZ geçen dosyalar (yol-haritasi/ dışında): `.yolharitasi.toml` (PIL kategorisi), `CLAUDE.md`, `docs/PILOT-VAREZ.md`,
  `docs/TASARIM.md`, `docs/YAYIN-METNI.md`, `motor/yolharitasi/dosya.py` (VAREZ adaptörü), `motor/yolharitasi/saglik.py`
  (`VAREZ_TASINACAK`), `tests/test_cizim.py`, `tests/test_ice.py`.
- Kasa içinde: Pilot VAREZ alanı ve kategorisi, Roadmap, SIMDI, Bitiş, Harita.canvas (üretilir), Sözlük, hafıza, fikirler, `_durum`
  (olay günlüğü, devir).
- VAREZ Şirket'te: `docs/plans/R-109-yol-haritasi-otomasyonu.md` yalnız işaretçi, `docs/PROGRESS.md` R-109 defteri,
  `docs/yol-haritasi/` kendi haritası. `PILOT-VAREZ.md` içeriği (köken istek, ölçümler, kurulum promptu) orada yok: taşınır.
- Git geçmişi: bütün commit yazarı VAREZ. Bu depo geliştirme deposu olarak kalır; geçmiş yeniden yazılmaz (K-0018).

## Dış tarama

Merdiven 1–2. basamakta durdu: iş mevcut yapının temizliği; yeni yapı ve dış bağımlılık yok, hazır araç gerekmez (`git grep`).

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- Yerel: `git grep -il varez`, `yh sor benzer`, VAREZ Şirket'te salt okuma `git grep -il "yol-haritasi\|yolharitasi"`. Ağ yok.

## Seçilen yol

Mevcut dosyalar temizlenir; VAREZ'e özgü içerik VAREZ'e taşınır, VAREZ'e özgü kod yerel bağlayıcıya (VAREZ tarafı) gider. Bekçi
testi geri dönüşü engeller. Yeni temiz repo yetenek bitince açılır (YAY-HER-1m ile birlikte).

## Neden hazırı değil

Hazır araç gereken bir iş değil; temizlik ve taşıma.

## Lisans

Yeni bağımlılık yok. Proje lisansı MIT (K-0021).

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · dependsOn / kilometre / efor -->

alan: YAY-HER
- 2 VAREZ'i repodan tamamen çıkar; yh kendi başına Claude skill'i (F-0004)
  - 2a Ürün amacı: 00 Proje Tanıtımı, TASARIM §0 ve README taslağı kişinin amaç cümleleriyle (yeni proje, yarım proje, doğru plan / analiz / soru, dosya düzeni, ana harita, gece ilerleme, ayrıntılı plan + benzer mimari, token tasarrufu, araştırmayla fikir)
  - 2b Pilot belgesi VAREZ'e: docs/PILOT-VAREZ.md içeriği VAREZ Şirket R-109 planına taşınır, buradan silinir (K-0019; VAREZ'e yazma bu karara dayanır)
  - 2c TASARIM'dan VAREZ: §1, §13, §17, §24 ve öteki VAREZ geçişleri genel anlatıma çevrilir; VAREZ'e özgü ölçüm ve adımlar 2b ile VAREZ'e gider
  - 2d Pilot VAREZ dalı haritadan çıkar: PIL kategorisi ve PIL-VZ alanı silinir; VAREZ'in kendi haritasında yoksa maddeler oraya taşınır; pil-vz bağımlılıkları temizlenir
  - 2e Kasa temizliği: kararlar, dersler, fikirler, Sözlük, devir ve olay günlüğünde VAREZ geçişleri genel ada; motor günlüğü yine okur (test); kasa örnek olarak kalır (K-0020)
  - 2f Testler ve ayar: test_cizim, test_ice fixture'ları genel ad; .yolharitasi.toml PIL kategorisi çıkar; YAYIN-METNI temiz
  - 2g CLAUDE.md (korunan yol): "İlk pilot VAREZ" satırı çıkar, amaç cümlesi girer; kişi onayıyla
  - 2h Bekçi testi: depoda VAREZ sözcüğü 0 (test); YAY-HER-1c bitince açılır
- 3 Yeni temiz repo (K-0018): yetenek bitince tek temiz commit; aynı sürüm VAREZ'e temiz commitle kurulur, VAREZ /yh ile sürer

## Etki

- YAY-HER-1b (ayrı yayın paketi) bu fikirle değişir: repo kendisi skill, yeni repo 3. madde. 1b iptal.
- YAY-HER-1c ve 1d sürer; 2h bekçi testi 1c'ye bağlı.
- YAY-HER-1 `dependsOn: pil-vz-1` 2d ile kalkar.
- VAREZ Şirket deposuna yazma olur (2b, 2d): K-0019 kararı izin; commit ve push yine kişinin.
