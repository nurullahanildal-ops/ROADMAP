---
tur: fikir
id: F-0039
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: M
merdiven: 3
dogrulandi: evet
maddeler: mot-bas-72, mot-bas-72a, mot-bas-72b, mot-bas-72c, mot-bas-72d
ilerleme: 5/5
uygulandi: 2026-12-02
---
# F-0039 Yapay görünümlü arayüz denetimi

## Amaç

Yeni projede tasarım aşamasında ve yarım projede arayüz dosyası varsa şablon görünümü yakala; kişi onayı olmadan düzeltme yok

## Kabul

- `yh hat kararlar iz [--yol]`: CSS / HTML / JSX'te belirlenebilir izleri `dosya:satır` listeler (mor-mavi degrade, degrade yazı,
  renkli parlama, emoji ikon, 800/900 başlık, rastgele boşluk değeri, `transition-all`, kart üstünde büyüme); derece ağır / hafif /
  temiz; temizse en çok 3 küçük öneri (test).
- Metin izleri Türkçe sözlükle: abartı kelime, ünlem, etiket ve buton sonunda nokta, yer tutucu, selamlama başlığı, doğrulanmamış
  sayı iddiası; İngilizce liste ayrı dosya (test).
- Tasarım yönü istemine (`yh hat kararlar istem`) "ürün adını değiştir, ekran yine uyuyor mu" testi ve yasak tarif sözcükleri
  (temiz, modern, şık, minimal) eklenir.
- Düzeltme kurulu tasarım skill'ine (brandkit ya da unslop kuruluysa) devredilir; yh yalnız denetler ve onay sorar; iyi ekran değiştirilmez.
- Atıf: uyarlanan iz listesi dosyasında ve README'de "heydamir/unslop, CC BY 4.0" satırı.
- Standart kitaplık, ağ yok; unittest, ruff, mypy temiz.

## Boyut gerekçesi

M: iz verisi + düzenli ifade tarayıcı + Türkçe metin sözlüğü + yön istemine iki kural + devir bağlantısı; görsel çekim yok.

## İç tarama

- MOT-BAS-1f tasarım kararları; `yh hat kararlar istem` (amaçtan 3 yön), brandkit devri ve `yh hat kararlar dogrula` (kontrast ≥ 4.5).
- `yh sor benzer "tasarım yönü arayüz yapay görünüm"`: benzer kayıt yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| heydamir/unslop | ? | ? | CC-BY-4.0 | Markdown / JS | 3 | uyarla | yapay arayüz iz listesi (`signs.md`), önce denetim → 5 satır yön → onay → 9 geçişte düzeltme; ad değiştir testi; kurallar İngilizce |
| anthropics/skills | ? | ? | Apache-2.0 | Markdown | 2 | ilham | frontend-design skill'i: şablon görünümden kaçınma yönergesi |
| nextlevelbuilder/ui-ux-pro-max-skill | ? | ? | MIT | Python | 1 | ilham | tasarım sistemi üretimi; devir hedefi (hat.md'de anılıyor) |

Liste kaynağı: serbest (kişinin verdiği bağlantı) + hat.md'de anılan tasarım skill'i.

## Sorgular

- AI generated UI slop detection rules gradient glow emoji icons
- frontend design skill avoid generic template look

## Seçilen yol

Uyarla (K-0199): unslop iz listesi belirlenebilir olanlarıyla Türkçe kurala dönüşür; yh denetler, düzeltmeyi tasarım skill'ine devreder.

## Neden hazırı değil

unslop görsel düzeltme yapar, Türkçe metin kuralı yok, yh tasarım kararına ve onay turuna bağlanmaz.

## Lisans

CC BY 4.0: uyarlanan liste için atıf şart (yazar ve depo bağlantısı); kod alınmaz. Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-BAS

- 1 Yapay görünümlü arayüz denetimi
  - 1a İz listesi verisi (görsel + metin) ve CC BY 4.0 atıf satırı
  - 1b `yh hat kararlar iz`: dosya:satır tarayıcı ve ağır / hafif / temiz derecesi, test
  - 1c Türkçe metin izleri sözlüğü, İngilizce ayrı, test
  - 1d Yön istemine ad değiştir testi ve yasak sözcükler; düzeltmenin tasarım skill'ine devri, yeni ve yarım hatta bağlama

## Etki

Yeni projenin arayüzü baştan şablon görünmez; yarım projede yapay izler onaylı, ölçülü düzeltilir.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-72a|MOT-BAS-72a]], [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-72b|MOT-BAS-72b]], [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-72c|MOT-BAS-72c]], [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-72d|MOT-BAS-72d]], [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-72|MOT-BAS-72]]
<!-- /yh:baglar -->
