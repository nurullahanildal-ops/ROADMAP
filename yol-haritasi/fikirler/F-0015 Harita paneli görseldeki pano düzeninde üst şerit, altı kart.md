---
tur: fikir
id: F-0015
durum: yerlesti
kaynak: kisi
tarih: 2026-11-27
boyut: L
merdiven: 1
dogrulandi: evet
maddeler: mot-hrt-13, mot-hrt-13a, mot-hrt-13b, mot-hrt-13c, mot-hrt-13d, mot-hrt-13e, mot-hrt-13f, mot-hrt-13g, mot-hrt-13h, mot-hrt-13i
ilerleme: 10/10
uygulandi: 2026-11-28
---
# F-0015 Harita paneli görseldeki pano düzeninde: üst şerit, altı kart, sağ ayrıntı, alt şerit; metro kalır

## Amaç

VS Code harita paneli kişinin verdiği görseldeki düzene gelir (3B ada grafiği hariç, metro görünümü kalır): üst şerit (durum ve dal seçicisi, kelimeli renk anahtarı, tema, gece sürücüsü hapı), altı kart (nerede kaldık + Sürdür, sırada 5, senden beklenen Onayla/Reddet + gece dalı İncele, sorunlar, yolda çıkan hatalar ret/ders, bitiş halkası + kilometre noktaları), sağ ayrıntı paneli (kabul tik listesi, kanıt, karar/ders, VS Code'da aç, geçmiş), alt şerit (7 günlük özet, son kararlar, gece raporu + limit halkaları), VS Code durum çubuğu satırı

## Kabul

- Panel açılınca pano görünümü gelir: üst şerit, altı kart ızgarası, sağ ayrıntı paneli, alt şerit. Metro görünümü bir sekmeyle açılır, bugünkü haliyle kalır.
- Üst şerit: durum ve dal seçicisi, kelimeli renk anahtarı (Tamamlanan, Devam eden, Yarım kalan, Sırada, Soru bekleyen, Engelli), tema düğmesi, gece sürücüsü hapı (canlı / durdu, yürüyen madde).
- Altı kart: nerede kaldık + Sürdür; sırada 5 madde; senden beklenen (Onayla / Reddet, gece dalı İncele); sorunlar; yolda çıkan hatalar (ret ve ders); bitiş halkası + kilometre noktaları.
- Karttaki bir maddeye tıklayınca sağ ayrıntı paneli açılır: kabul tik listesi, kanıt, karar / ders, VS Code'da aç, geçmiş.
- Alt şerit: 7 günlük özet, son kararlar, gece raporu ve iki hesabın limit halkaları.
- VS Code durum çubuğunda tek satır: yüzde, yürüyen madde, bekleyen soru sayısı.
- Bütün veri tek kaynaktan (`agac.json` + `_durum`), panel ayrı hesap yapmaz. Tarayıcıda açılan `Harita.html` aynı panoyu salt görünüm gösterir.
- Test: kokpit testinde her bölümün verisi ve boş durum metni; kişinin gözü son maddede.

## Boyut gerekçesi

L: panelin yerleşimi baştan değişiyor ve altı kartın her biri ayrı veri istiyor. Veri parçalarının çoğu zaten var (sıra, sorular, sorunlar, olaylar, limit, gece raporu); iş onları pano alanlarına toplamak ve yeni yerleşimi kurmak.

## İç tarama

Basamak 1: panel ve verinin büyük kısmı projede var, genişletilir.

- `harita/harita.html` + `harita/kokpit.js`: bugünkü kokpit (son bakış, süzgeç, kök, yol, çekmece). Metro görünümü burada; kalacak.
- `eklenti/yh-harita/extension.js`: webview paneli, durum çubuğu öğesi (`createStatusBarItem`), webview mesajları (`onDidReceiveMessage`).
- `motor/yolharitasi/haritaveri.py`: `agac.json` üretir (durum adları, yarım ayrımı MOT-HRT-12).
- Hazır veri: `sira` (sırada), `beyin.bekleyen_sorular` (senden beklenen), sorunlar, `olaylar.jsonl` (`bitti_reddi`, ders), `limit.json`, `kos.rapor_yaz` (gece raporu), `kos_canli.json` (sürücü hapı).
- `tests/test_harita_kokpit.py`: kokpit testi, genişletilir.

## Dış tarama

Basamak 1'de durdu, dış tarama gerekmez.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer` "harita paneli pano düzeni üst şerit kartlar sağ ayrıntı alt şerit": yok.
- Kod araması: `kokpit`, `createStatusBarItem`, `onDidReceiveMessage`, `kos_canli`, `limit.json`.

## Seçilen yol

Var olanı genişlet: önce `haritaveri` pano alanlarını tek yerde üretir, sonra `kokpit.js` yeni yerleşimi çizer, metro görünümü sekmeye geçer. Düğmeler (Sürdür, Onayla / Reddet, İncele) eklentide `yh` komutlarına bağlanır; tarayıcıda yalnız görünür.

Ajan varsayımı (kişi uyurken, soru turu yapılmadı; sabah değiştirilebilir): varsayılan görünüm pano, metro ikinci sekme. 3B ada grafiği kapsam dışı (amaçta yazıyor). Renkler bugünkü durum tablosundan.

## Neden hazırı değil

Basamak 1'de durdu: iş bu motorun kendi verisine ve paneline bağlı, dış araç gerekmez.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · dependsOn / kilometre / efor -->

alan: MOT-HRT

- 13 Pano düzeni: üst şerit, altı kart, sağ ayrıntı, alt şerit; metro sekmede kalır | sade: Harita paneli tek bakışta her şeyi gösteren panoya döner.
  - 13a Pano verisi: haritaveri altı kartın, şeritlerin ve durum çubuğunun alanlarını agac.json'a tek yerden yazar | sade: Panonun bütün bilgisi tek dosyadan gelir.
  - 13b Yerleşim iskeleti: üst şerit, altı kart ızgarası, sağ ayrıntı, alt şerit; metro görünümü ikinci sekme | sade: Panel yeni düzene geçer, eski metro görünümü sekmede kalır.
  - 13c Üst şerit: durum ve dal seçicisi, kelimeli renk anahtarı, tema, gece sürücüsü hapı | sade: Üstte durum, renkler ve gece koşusu görünür.
  - 13d Kartlar 1: nerede kaldık + Sürdür, sırada 5, senden beklenen Onayla / Reddet + gece dalı İncele | sade: Nerede kalındığı, sıradaki işler ve kişiden beklenenler kartta durur.
  - 13e Kartlar 2: sorunlar, yolda çıkan hatalar (ret ve ders), bitiş halkası + kilometre noktaları | sade: Sorunlar, hatalar ve bitişe ne kaldığı kartta durur.
  - 13f Sağ ayrıntı paneli: kabul tik listesi, kanıt, karar / ders, VS Code'da aç, geçmiş | sade: Bir işe tıklayınca bütün ayrıntısı sağda açılır.
  - 13g Alt şerit: 7 günlük özet, son kararlar, gece raporu ve limit halkaları | sade: Altta son hafta, kararlar ve gece koşusunun özeti durur.
  - 13h Durum çubuğu satırı ve düğme eylemleri: Sürdür, Onayla / Reddet, İncele eklentide yh komutuna bağlanır | sade: Paneldeki düğmeler gerçekten iş yaptırır.
  - 13i Kokpit testi her bölüm ve boş durum; ekran görüntüsü kişinin gözüne | sade: Pano testle denenir, son bakışı kişi yapar.

## Etki

- Sıra: 13a önce; 13b 13a'ya, 13c–13g 13b'ye, 13h 13d'ye, 13i hepsine bağlı.
- F-0018 (Claude'a sor düğmeleri) 13d / 13e kartlarına düğme ekler; 13e'den sonra gelir.
- F-0016 (Sorular paneli, MOT-KOS-34a / 35c) "senden beklenen" kartına taşınır; çift görünüm kalmaz.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Harita 5 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-13a|MOT-HRT-13a]], [[Harita 5 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-13b|MOT-HRT-13b]], [[Harita 5 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-13c|MOT-HRT-13c]], [[Harita 5 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-13d|MOT-HRT-13d]], [[Harita 5 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-13e|MOT-HRT-13e]], [[Harita 5 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-13f|MOT-HRT-13f]], [[Harita 5 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-13g|MOT-HRT-13g]], [[Harita 5 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-13h|MOT-HRT-13h]], [[Harita 5 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-13i|MOT-HRT-13i]], [[Harita 5 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-13|MOT-HRT-13]]
<!-- /yh:baglar -->
