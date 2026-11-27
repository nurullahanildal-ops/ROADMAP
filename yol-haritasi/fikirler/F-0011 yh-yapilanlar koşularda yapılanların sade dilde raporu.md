---
tur: fikir
id: F-0011
durum: yerlesti
kaynak: kisi
tarih: 2026-11-27
boyut: L
merdiven: 1
dogrulandi: evet
maddeler: mot-gor-4, mot-gor-4a, mot-gor-4b, mot-gor-4c, mot-gor-4d, mot-gor-4e, mot-gor-4f, mot-gor-5, mot-gor-5a, mot-gor-5b, mot-gor-5c, mot-gor-5d, mot-gor-5e, mot-gor-5f
ilerleme: 14/14
uygulandi: 2026-11-28
---
# F-0011 yh-yapilanlar: koşularda yapılanların sade dilde raporu

## Amaç

Kod bilmeyen biri de yh koşularıyla ne yapıldığını ve maddelerin hangi amaçla ilerlediğini anlasın. /yh-yapilanlar son koşudan beri, /yh-tumyapilanlar en baştan beri. Harita bir sunum gibi okunur: renk, çizgi ve işaretler nerede olduğumuzu ve ne kadar kaldığını anlatır; sade açıklama haritadan token harcamadan okunur.

## Kabul

- `yh yapilanlar` son koşunun, `yh yapilanlar --tum` günlüğün başından bu yana olgularını toplar: biten maddeler, her birinin amaç zinciri (madde › üst madde › alan › kilometre taşı ve amacı), kanıt özeti, açılan / kapanan sorunlar, kararlar, iptal / askı, kapanmayanlar, ilerleme yüzdesi; olgular amaca göre gruplanır (test).
- Koşu sınırı belli: `kos sur` başlarken `kos_sur_basla` olayı yazılır; son koşu = son başla..bitti (sürüyorsa şimdiye kadar); sohbet içi kos için ardışık `kos_kaydet` bloğu; eski günlükte başla yoksa önceki `kos_sur_bitti`'den sonrası (test).
- Obsidian notu: `yol-haritasi/rapor/Yapılanlar.md` ve `Tüm yapılanlar.md`; olgu bölümü kodun sahip olduğu blokta yenilenir, ajanın yazdığı sade anlatım bloğu ayrı ve korunur; terminal özeti en çok 10 satır (test).
- Komutlar `commands/yh-yapilanlar.md` ve `commands/yh-tumyapilanlar.md`: motoru çalıştırır, ajan her maddeyi üç soruyla sade dile çevirir (ne yapıldı / neden / kişiye ne kazandırdı); madde kodu, dosya yolu, fonksiyon adı sade bölümde geçmez, gerekli terim `Sözlük.md`'den açıklanır (test: sade bölüm denetimi).
- Komut çalışınca yh-agac haritası Obsidian'da kendiliğinden açılır (eklentinin `obsidian://` adresi); `--acma` ile kapanır; açılamazsa adres yazılır, komut düşmez (test). K-0067 (K-0061 ve K-0066'nın yerine).
- Her maddenin kalıcı tek satırlık sade açıklaması var (`sade::`); madde eklenirken yazılır, eskilerin eksiği bir kez toplu dolar; rapor ve harita bunu okur, yeniden token harcanmaz (test). K-0064.
- Ana dallar projeye göre işlevsel kategorilerdir (arayüz / işleyiş / veri gibi); alan → ana dal eşlemesini ajan önerir, kişi bir kez onaylar (test). K-0062.
- yh-agac eklentisi sunum görünümü (Harita.html yazılmaz): soldan sağa yol (geçilen durak yeşil, Buradasın, ilerisi gri), ana dal şeritleri, her madde görünür; ana dala tıklayınca diğerleri hayalet, alt dala tıklayınca yalnız onun maddeleri; renk anahtarı ve yüzdeler; var olan sürükleme, not açma, canlı vurgu korunur (test). K-0062, K-0063, K-0067.
- `Harita.canvas` aynı veriden sade özet: metin kutuları, durum renkleri, ilerleme çubuğu, Buradasın, bağımlılık okları; tek sıraya yayılmaz (test).
- Görsel deneme: kişi iki haritaya bakıp nerede olduğumuzu ve ne kadar kaldığını söyleyebiliyor (kişi onayı).
- Uçtan uca: örnek kasada bir koşu sonrası iki komut çalışır, iki not güncel, `yh dogrula` temiz (test).

## Boyut gerekçesi

L (önce M; sunum haritası eki büyüttü). Rapor kısmı M: veri (olay günlüğü, harita, kilometre amaçları, sözlük) ve rapor kalıbı (gece raporu, madde raporu) hazır; yeni olan bir toplayıcı, bir koşu sınırı olayı, iki not ve iki komut dosyası. Yeni veri modeli yok. Ek: sade satır alanı, ana dal eşlemesi, eklentinin okuduğu konum dosyasının genişlemesi, eklentiye sunum görünümü ve Canvas çizicisi; var olan soy ağacı yerleşimi (`cizim.py`) yeniden düzenlenir.

## İç tarama

- `kos.rapor_yaz` gece raporu: tek koşu, biten / askıya alınan / kapanmayan; dili teknik, amaç zinciri yok. Toplayıcının temeli olur.
- `bilgi.rapor_ac` (`yh rapor <ID>`): tek madde ve çocuklarının olayları. Madde başına olgu toplamada yeniden kullanılır.
- `_durum/olaylar.jsonl`: bitti, kos_kaydet, sorun, karar, iptal, kos_sur_bitti olayları var; koşu başlangıç olayı yok (eklenecek).
- `katman.sozluk_oku` / `Sözlük.md`: terimlerin sade karşılığı; ajan sadeleştirirken bunu kullanır.
- `kilometre/` notları ve fikir kartlarının `Amaç` bölümü: "hangi amaçla" sorusunun kaynağı.
- `cizim.py` soy ağacı: 22 not kutusu tek sırada (5100 × 360 px); kutu notun teknik içeriğini gösterir, ilerleme ve şu anki yer görünmez. Kişi "dağınık" buldu.
- `_durum/agac.json`: düğüm yerleşimi hazır; sunum verisi bunun genişlemesi olur.
- `eklenti/yh-agac` (MOT-GOR-2): kendi Obsidian eklentimiz; tıklanır, sürüklenir düğümler, komşu vurgusu, çalışan işin canlı vurgusu; node sınaması `tests/js/agac_sinama.js`. Etkileşimli harita bunun üstüne kurulur (merdiven 1).
- `kur_kullanici.py` `commands/yh*.md` dosyalarını glob ile kurar; yeni komut dosyaları ek kurulum işi istemez.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

Merdiven 1'de durdu: veri ve rapor kalıbı projede var; dış tarama gerekmez.

## Sorgular

- iç: `yh sor benzer` (3 sorgu, sonuç yok), `rapor`, `ozet`, `kos_sur_bitti`, `sozluk` kod araması.

## Seçilen yol

Var olan gece raporu ve olay günlüğü üstüne ince bir toplayıcı (`yh yapilanlar [--tum]`). Motor yalnız olgu toplar (K-0058); sade dili komut dosyası üzerinden ajan yazar. Çıktı Obsidian notu + kısa terminal özeti (K-0057). İki kapsam iki komut (K-0059). Alan MOT-GOR (K-0060). Harita: Canvas tıklama ve saydamlık yapamadığından etkileşim var olan yh-agac eklentisine eklenir (K-0067; önce seçilen Harita.html, eklenti fark edilince bırakıldı, K-0065); Canvas sade özet olarak kalır. Sade satır kalıcı alan, bir kez yazılır (K-0064).

## Neden hazırı değil

Commit tabanlı değişiklik günlüğü araçları commit iletisini özetler; yh'nin amaç zincirini (madde › alan › kilometre taşı) ve sorun / karar bağlarını bilmez. Projedeki gece raporu da tek koşuyu teknik dille verir. Obsidian'ın grafik görünümü ve Canvas tıklamayla dal seçme / hayalet görünüm sunmuyor; kendi eklentimiz bu yüzden genişler.

## Lisans

Yeni dış bağımlılık yok; yalnız standart kitaplık.

## Yapı taslağı

alan: MOT-GOR

- 1 yh-yapilanlar: koşularda yapılanların sade dilde raporu (F-0011)
  - 1a Koşu sınırı: kos sur başlarken kos_sur_basla olayı; son koşu aralığı = son başla..bitti ya da şimdiye; sohbet içi kos için ardışık kos_kaydet bloğu; eski günlükte önceki kos_sur_bitti'den sonrası (test)
  - 1b yh yapilanlar [--tum] toplayıcı: biten maddeler + amaç zinciri (madde › üst › alan › kilometre amacı), kanıt özeti, sorunlar, kararlar, iptal / askı, kapanmayanlar, ilerleme; amaca göre gruplu (test)
  - 1c Obsidian notu rapor/Yapılanlar.md ve Tüm yapılanlar.md: olgu bloğu kodun, sade anlatım bloğu ajanın ve korunur; terminal özeti en çok 10 satır (test)
  - 1d Komut dosyaları yh-yapilanlar.md ve yh-tumyapilanlar.md: ne yapıldı / neden / ne kazandırdı; sade bölümde madde kodu, dosya yolu, fonksiyon adı yok, terim Sözlük.md'den (test: sade bölüm denetimi)
  - 1f Harita otomatik açılsın: iki komut sonunda yh-agac haritası Obsidian'da açılır; --acma ile kapanır (test)
  - 1e Uçtan uca: örnek kasada koşu sonrası iki komut, iki not güncel, dogrula temiz (test)
- 2 Sunum haritası: yh-agac eklentisi genişler + sade Harita.canvas, aynı veriden (F-0011)
  - 2a Sade satır: kalıcı sade:: alanı, ekle --sade, eksik listesi, dogrula denetimi (test)
  - 2b Ana dallar: projeye göre işlevsel kategoriler, alan eşlemesi, kişi bir kez onaylar (test)
  - 2c Sunum verisi: _durum/agac.json genişler (test)
  - 2d yh-agac sunum görünümü: yol, şeritler, tıkla / hayalet / içe in, renk anahtarı (test)
  - 2e Harita.canvas sade özet (test)
  - 2f Görsel deneme: kişi onayı

## Etki

Kişi ve kod bilmeyen paydaş, koşuların ne yaptığını haritayı okumadan görür. Gece koşusunun sabah özeti amaç diliyle okunur. Kos sürücüsüne tek olay eklenir; var olan raporlar değişmez. Harita.canvas biçimi değişir (soy ağacı yerine sade yol özeti); hat komutlarının verdiği soy ağacı bağlantısı yeni haritaya gider.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek#^mot-gor-4a|MOT-GOR-4a]], [[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek#^mot-gor-4b|MOT-GOR-4b]], [[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek#^mot-gor-4c|MOT-GOR-4c]], [[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek#^mot-gor-4d|MOT-GOR-4d]], [[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek#^mot-gor-4e|MOT-GOR-4e]], [[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek#^mot-gor-4f|MOT-GOR-4f]], [[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek#^mot-gor-4|MOT-GOR-4]], [[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek#^mot-gor-5a|MOT-GOR-5a]], [[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek#^mot-gor-5b|MOT-GOR-5b]], [[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek#^mot-gor-5c|MOT-GOR-5c]], [[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek#^mot-gor-5d|MOT-GOR-5d]], [[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek#^mot-gor-5e|MOT-GOR-5e]], [[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek#^mot-gor-5|MOT-GOR-5]], [[Bilgi katmanı ve görünüm 3 — Projeyi baştan sona tek yerden görmek#^mot-gor-5f|MOT-GOR-5f]]
<!-- /yh:baglar -->
