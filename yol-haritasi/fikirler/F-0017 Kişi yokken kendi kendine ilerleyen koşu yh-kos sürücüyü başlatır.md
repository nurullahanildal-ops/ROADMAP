---
tur: fikir
id: F-0017
durum: yerlesti
kaynak: kisi
tarih: 2026-11-27
boyut: M
merdiven: 1
dogrulandi: evet
maddeler: mot-kos-36, mot-kos-36a, mot-kos-36b, mot-kos-36c, mot-kos-36d, mot-kos-36e, mot-kos-36f, mot-kos-36g
ilerleme: 8/8
uygulandi: 2026-11-28
---
# F-0017 Kişi yokken kendi kendine ilerleyen koşu: yh-kos sürücüyü başlatır ve kişi dönünce durur, yh-gece gece koşusu

## Amaç

Kişi bilgisayar başında değilken işler haritaya göre kendiliğinden ilerlesin (K-0084). /yh-kos sürücüyü ayrı süreçte hemen başlatır, sohbet kapansa da sürer, kişi dönünce (sohbete yazınca ya da dur deyince) eldeki maddeyi bitirip durur ve 'sen yokken' özeti verir. /yh-gece aynı mantık: gece dalı açar, limit bitince sıfırlanmayı bekler, kişi dönüşünde durmaz, sabah gece raporu yazar

## Kabul

- `/yh-kos`: sürücüyü ayrı süreçte hemen başlatır (sohbet döngüsü değil), tek satır pid + sıradaki madde verir; `/yh-kos durum` bugünkü gibi.
- Kişi sohbete yazınca ya da `yh kos dur` deyince sürücü eldeki maddeyi bitirir, yenisini başlatmaz, durur; ilk yanıtta "sen yokken" özeti (biten, açılan soru, kapanmayan) görünür.
- `/yh-gece`: gece dalı açar, limitte sıfırlanmayı bekleyip sürer, kişi yazınca durmaz, bitişte gece raporu yazar.
- Gece kipinde sürücü çökerse bekçi yeniden başlatır; plan bitince ya da hazır madde kalmayınca başlatmaz.
- İki kip de soruda durmaz (F-0016); hazır iş bitince durur.
- Kurulum iki komutu da kurar.
- Uçtan uca test (sahte claude): kos kipi dur isteğinde eldeki maddeden sonra durur; gece kipi dur isteğini yok sayar, limitte bekler, rapor yazar; bekçi ölü sürücüyü yeniden başlatır.

## Boyut gerekçesi

M: sürücü (`kos sur`), devir (`kos devret`), gece dalı, limit beklemesi ve gece raporu zaten var. Yeni olan kip ayrımı, dur isteği, kişi dönüşünü yakalayan kanca, "sen yokken" özeti, iki komut ve kalıcı bekçi.

## İç tarama

Basamak 1: büyük kısmı var.

- `motor/yolharitasi/kos.py`: `sur` (limitte `_limit_bekle`, soruda sürer), `devret` (ayrı süreç, `_surucu_baslat`), `gece_dali`, `rapor_yaz`, `canli_surucu` / `canli_bitir`, motor kodu değişince yeniden başlama.
- `motor/yolharitasi/kanca.py`: `baslangic`, `bitis`, `yazma`, `kapanis` kancaları; kişi dönüşü için UserPromptSubmit buraya eklenir.
- `motor/yolharitasi/yapilanlar.py`: `kos_sur_basla` aralığından yapılanlar; "sen yokken" özeti bunu kullanır.
- `commands/yh-kos.md`: bugün sohbet döngüsü; sürücü başlatıcıya döner.
- Geçici bekçi: 2026-11-28 gecesi Windows görevi `yh-kos-bekci` (20 dk; sürücü yoksa ve çökme / limit / azami tur ise `kos devret`). Kalıcısı bu fikirle motora girer.

## Dış tarama

Basamak 1'de durdu, dış tarama gerekmez.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer` "yh-kos sürücüyü başlatır kişi dönünce durur yh-gece gece koşusu": yok.
- Kod araması: `devret`, `_limit_bekle`, `gece_dali`, `rapor_yaz`, `canli_surucu`, `kos_sur_basla`.

## Seçilen yol

Sürücüye kip ayarı: `kos` (gece dalı yok, limitte durur, dur isteğinde eldeki maddeden sonra durur) ve `gece` (gece dalı, limit bekler, dur isteğini yok sayar, rapor yazar). Dur isteği `_durum/` altında bir işaret dosyası; sürücü madde arasında bakar. Kişi dönüşünü UserPromptSubmit kancası yakalar: kos kipinde sürücü canlıysa işareti yazar.

Ajan varsayımı (kişi uyurken, soru turu yapılmadı; sabah değiştirilebilir): kos kipi limitte bekler mi? K-0084 limit beklemesini gece koşusuna yazdığı için kos kipi limitte durur. Bekçi Windows'ta zamanlanmış görev, motor `yh kos bekci` komutunu verir; görevi kurmak kurulum betiğinin işi ve kişiye sorulur.

## Neden hazırı değil

Basamak 1'de durdu: iş bu motorun kendi sürücüsüne bağlı.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · dependsOn / kilometre / efor -->

alan: MOT-KOS

- 36 Kişi yokken koşu: yh-kos sürücüyü başlatır, kişi dönünce durur; yh-gece gece koşusu | sade: Kişi yokken işler kendiliğinden ilerler.
  - 36a Sürücü kipi: kos (dal yok, limitte durur, dur isteğinde durur) ve gece (gece dalı, limit bekler, dur isteğini yok sayar, rapor) | sade: Gündüz ve gece koşusu ayrı kurallarla yürür.
  - 36b Dur isteği: yh kos dur işaret yazar; sürücü madde arasında görür, eldeki maddeyi bitirip durur | sade: Dur denince koşu eldeki işi bitirip durur.
  - 36c Kişi dönüşü: UserPromptSubmit kancası kos kipinde canlı sürücüye dur isteği yazar | sade: Kişi yazınca gündüz koşusu kendiliğinden durur.
  - 36d Sen yokken özeti: sürücü durunca biten, açılan soru ve kapanmayan madde kısa özeti kişinin ilk yanıtında | sade: Kişi dönünce yokken ne yapıldığını görür.
  - 36e Komutlar: /yh-kos sürücüyü başlatır (durum kalır), yeni /yh-gece; kurulum ikisini kurar | sade: İki komutla gündüz ve gece koşusu başlar.
  - 36f Bekçi: yh kos bekci ölü gece sürücüsünü yeniden başlatır; plan bitince ya da hazır iş yokken başlatmaz | sade: Gece koşusu çökerse kendiliğinden yeniden başlar.
  - 36g Uçtan uca test: dur isteği, kişi dönüşü, gece kipi limit beklemesi, bekçi | sade: İki koşu da tek testte denenir.

## Etki

- Sıra: 36a önce; 36b 36a'ya, 36c 36b'ye, 36d 36b'ye, 36e 36a'ya, 36f 36a'ya, 36g hepsine bağlı.
- F-0016 MOT-KOS-35a (sohbet koşusu soruda durmaz) /yh-kos sürücüye geçince sürücünün davranışına düşer; 35e'deki "sohbet koşusu" ifadesi 36e ile birlikte güncellenir.
- Geçici `yh-kos-bekci` ve `yh-kos-0511` Windows görevleri 36f bitince silinir (kişiye sorulur).

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-36a|MOT-KOS-36a]], [[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-36|MOT-KOS-36]], [[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-36b|MOT-KOS-36b]], [[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-36c|MOT-KOS-36c]], [[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-36d|MOT-KOS-36d]], [[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-36e|MOT-KOS-36e]], [[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-36f|MOT-KOS-36f]], [[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-36g|MOT-KOS-36g]]
<!-- /yh:baglar -->
