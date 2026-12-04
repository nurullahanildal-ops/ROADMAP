---
tur: fikir
id: F-0059
durum: yerlesti
kaynak: kisi
tarih: 2026-12-04
boyut: M
merdiven: 5
dogrulandi: evet
maddeler: mot-bas-137, mot-bas-137a, mot-bas-137b, mot-bas-137c, mot-bas-138, mot-bas-138a
ilerleme: 6/6
uygulandi: 2026-12-04
---
# F-0059 Yazılım dışı proje şablonları: web sitesi, ticaret, içerik

## Amaç

Başlangıç hattı site kurma, ürün bulup satma ve içerik üretip paylaşma projelerini de doğru sorularla planlar; dış eylem kategorileri kişi kapısındadır.

## Kabul

- `sablonlar/web-sitesi`, `sablonlar/ticaret`, `sablonlar/icerik` var; her biri kategori seti, bitti tanımı ve evre bilgisi taşır, `sablon_oku` ile yüklenir.
- Yayın, paylaşım, ilan, fiyat değişikliği ve para kategorileri kişi kapısında (`kisi_gereken_kategoriler`) ya da `dis_eylem` türünde (F-0057).
- Başlangıç hattı nottan ya da amaçtan şablon önerir; kişiye tek soru gider (önerilen önde).
- Her şablon için test: yüklenir, kategoriler eşsiz, bitti tanımı dolu, dış eylem kategorileri kapıda.

## Boyut gerekçesi

M: üç şablon dosyası, başlangıç hattında şablon seçimi, testler. Şablon okuma ve iki örnek şablon hazır.

## İç tarama

- `sablonlar/yazilim/sablon.toml`, `sablonlar/donanim-3b/`: şablon biçimi (kategori, evre, bitti tanımı, faktör).
- `ayar.sablon_oku` (motor/yolharitasi/ayar.py) ve `hat.py:41`: şablon okuma, aşama listesi.
- Testler: `tests/test_sablon_3b.py`, `tests/test_evre_sablon.py`, `tests/test_sablon_ust_duzey.py`: yeni şablon testleri bunları örnek alır.
- Kararlar: K-0256, K-0257.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| github/spec-kit | 153681 | 2026-12-03 | MIT | Python | 1 | ilham | liste kaynağı: serbest; plan öncesi belirtim şablonları, yazılım odaklı |
| danielmiessler/LifeOS | 20726 | 2026-11-18 | MIT | TypeScript | 1 | ilham | liste kaynağı: serbest; beceri başına kurulum rehberi, ideal durum ölçütleri |
| domenicosolazzo/awesome-okr | 1824 | 2022-08-10 | CC0-1.0 | - | 1 | ilham | liste kaynağı: awesome-okr; hedef / ölçülebilir sonuç kalıbı, bitti tanımına |

## Sorgular

- K-0256: yh'de yalnız dış ajan işleri (şablon, asistanın "site yap / ürün sat" komutunu planlamak için).
- K-0257: dış eylemde tek onay.

## Seçilen yol

Var olan şablon biçimiyle üç yeni TOML dosyası; başlangıç hattına şablon önerisi.

## Neden hazırı değil

Benzerler yazılım belirtimi ya da hedef listesi; yh'nin kategori, evre ve bitti tanımı biçimine uyan hazır şablon yok.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-BAS

- 1 Yazılım dışı şablonlar
  - 1a Web sitesi şablonu: içerik, tasarım, alan adı / barındırma, arama görünürlüğü, yayın; yayın kişi kapısında, test | sade: "Site yap" denince yh doğru başlıklarla ve sorularla plan kurar. | dosyalar: sablonlar/web-sitesi/sablon.toml, tests/test_sablon_web.py | paralel
  - 1b Ticaret şablonu: pazar araştırması, ürün seçimi, tedarik, fiyat, içerik, mağaza / platform, satış sonrası, hesap; ilan / fiyat / para dış eylem, test | sade: "Ürün bul, sat" denince yh araştırmadan satışa kadar planlar; satış adımları onaysız yürümez. | dosyalar: sablonlar/ticaret/sablon.toml, tests/test_sablon_ticaret.py | paralel
  - 1c İçerik şablonu: konu, üretim, görsel, takvim, paylaşım, ölçüm; paylaşım kişi kapısında, test | sade: İçerik üretip paylaşma işi de planlanır; paylaşım onaylı yapılır. | dosyalar: sablonlar/icerik/sablon.toml, tests/test_sablon_icerik.py | paralel
- 2 Şablon seçimi | sonra: 1
  - 2a Başlangıç hattında şablon önerisi: nottan / amaçtan öneri, kişiye tek soru, test | sade: Yeni projede yh hangi şablonun uyduğunu kendisi önerir. | dosyalar: motor/yolharitasi/hat.py, tests/test_sablon_secim.py

## Etki

F-0058 sürücüsü yeni proje notunda (site, satış, içerik) bu şablonla başlangıç hattını açar. Diğer işlerden bağımsız; paralel yürür.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Başlangıç hattı 18 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-137a|MOT-BAS-137a]], [[Başlangıç hattı 18 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-137b|MOT-BAS-137b]], [[Başlangıç hattı 18 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-137c|MOT-BAS-137c]], [[Başlangıç hattı 18 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-137|MOT-BAS-137]], [[Başlangıç hattı 18 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-138a|MOT-BAS-138a]], [[Başlangıç hattı 18 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-138|MOT-BAS-138]]
<!-- /yh:baglar -->
