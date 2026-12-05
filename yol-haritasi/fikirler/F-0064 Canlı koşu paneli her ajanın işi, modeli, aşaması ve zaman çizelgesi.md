---
tur: fikir
id: F-0064
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
merdiven: 1
boyut: M
dogrulandi: evet
maddeler: mot-hrt-48, mot-hrt-48a, mot-hrt-48b, mot-hrt-49, mot-hrt-49a, mot-hrt-49b, mot-hrt-50, mot-hrt-50a, mot-hrt-50b
ilerleme: 9/9
uygulandi: 2026-12-05
---
# F-0064 Canlı koşu paneli: her ajanın işi, modeli, aşaması ve zaman çizelgesi

## Amaç

Koşu sürerken kişi ajan sayısını, her ajanın işini/modelini/son adımını, sürücü aşamasını ve donma şüphesini panelden görür; '0 adım · Adım bekleniyor' yanıltmaz

## Kabul

- Koşu sürerken kenar kokpit ve bant her çalışan ajan için: kod, başlık, model, efor, hesap, başlama saati, adım sayısı, son araç + ayrıntı + "N dk önce".
- Başlıkta ajan sayısı ("2 ajan çalışıyor").
- Ajan arasında sürücünün işi görünür: "sıradaki seçiliyor", "tam test koşuyor 3 dk", "birleştiriyor", "limit bekleniyor 06:20".
- Araç sonucu gelmeden ya da hiç olay olmadan 10 dk+ sessizlik: "takılmış olabilir" uyarısı (pid yaşıyor mu ile birlikte).
- Bu koşunun zaman çizelgesi: saat · olay · madde (son 20).
- "0 adım · Adım bekleniyor" yalnız gerçekten ilk araç gelmeden önce, aşama metniyle birlikte görünür.

## Boyut gerekçesi

M: motor (kos.py, yuva.py canlı kayıt) + eklenti (extension.js, kokpit.js) + testler; yeni modül yok.

## İç tarama

- Kök neden: paralel yuva kipinde işçi adımları `kos_canli.json → yuvalar[k]` alanına yazılır (`yuva.arac`, motor/yolharitasi/yuva.py:264; kos.py:2403-2408 `claude_calistir`). Panel üst düzey `madde.adim` ve CANLI.md okur (eklenti/yh-harita/extension.js:155 `canliDurum`, :755 `kenarCanli`). Kanıt: MOT-PRJ-1b 34 araç çağrısı, CANLI.md'de 0 adım (2026-12-05 02:31-02:45).
- Yuvada zaten duran ama gösterilmeyen: model, efor, hesap, baslangic, arac, arac_zaman, arac_bitti, ayrinti, adim (yuva.py `ac` / `arac`).
- Sürücü aşaması (seçim, tam test, birleştirme, limit bekleme) kaydedilmiyor; `kos_sur_tur` / `kos_birlestir` olayları var ama bant okumuyor.
- `kosOzeti` (extension.js:91) olaylar.jsonl'yi zaten okuyor: zaman çizelgesi buradan çıkar.
- MOT-KOS-114a / 114b (bayat canlı not "son yürüyen") bu fikre ek sayılır.

## Dış tarama

Dış depo gerekmez: iç kodda kökü ve hazır parçalar var (iç tarama). Ağ taraması yapılmadı.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- yh sor benzer: 'koşu durumu model ajan sayısı panel', 'adım bekleniyor' → MOT-KOS-114a/b (ek), MOT-BAS-111, MOT-KOS-49; kod: grep 'Adım bekleniyor', canliDurum, yuva.arac

## Seçilen yol

kendimiz: yuva kaydını panel veri modeline taşı; sürücü aşamasını canlı kayda yaz; olay günlüğünden çizelge.

## Neden hazırı değil

Veri yh'nin kendi canlı kaydında; dış araç bu kaydı bilmez.

## Lisans

Kod alınmıyor.

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · ek: `| sade: …` `| dosyalar: a.py, b/` `| sonra: 1a` `| paralel` (alt maddeler varsayılan sıralı; dallar şerittir) -->

alan: MOT-HRT

- 1 Motor: yuva adımları ve sürücü aşaması canlı kayda | dosyalar: motor/yolharitasi/yuva.py, motor/yolharitasi/kos.py, tests/test_kos_canli_yuva.py
  - 1a Yuva adım halkası | sade: `yuva.arac` her araçta `yuvalar[k].adimlar` (son 8: saat, araç, ayrıntı) tutar; CANLI.md yuva başına bölüm (`## Yuva K: KOD · model`) yazar; tek madde kipi eskisi gibi
  - 1b Sürücü aşaması | sade: `canli_asama(ayar, ad, ayrinti)` → `surucu.asama`, `asama_zaman`; sürücü döngüsü seçim / tam test / birleştir / limit bekleme / tur sonu noktalarında yazar | sonra: 1a
- 2 Eklenti: çok ajanlı canlı bant | sonra: 1 | dosyalar: eklenti/yh-harita/extension.js, harita/kokpit.js, tests/test_eklenti_canli_yuva.py
  - 2a `canliDurum` yuva listesi + aşama + sağlık | sade: her yuva için model, efor, hesap, başlangıç, adım, son araç, "N dk önce", bekleyen araç süresi; 10 dk+ sessizlikte `takildi` işareti; MOT-KOS-114b bayat not görünümü buraya bağlanır
  - 2b Kenar kokpit ve bant çizimi | sade: başlıkta "N ajan çalışıyor", ajan başına satır; "Adım bekleniyor" yerine sürücü aşaması; takılma uyarısı | sonra: 2a
- 3 Koşu zaman çizelgesi | sonra: 2 | dosyalar: eklenti/yh-harita/extension.js, harita/kokpit.js, tests/test_eklenti_canli_yuva.py
  - 3a Çizelge | sade: `kosOzeti` bu koşunun son 20 olayını (saat, sade olay adı, madde, yuva) döndürür; bantta açılır liste "Bu koşuda ne oldu"
  - 3b Gerçek deneme | sade: 2 yuvalı kısa koşuda panel ekran görüntüsü; adım sayısı olaylar.jsonl araç sayısıyla tutar | sonra: 3a

## Etki

Kişi koşunun dondu mu çalışıyor mu olduğunu panelden anlar; 'Adım bekleniyor' yanıltması biter.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Harita 11 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-48a|MOT-HRT-48a]], [[Harita 11 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-48b|MOT-HRT-48b]], [[Harita 11 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-48|MOT-HRT-48]], [[Harita 11 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-49a|MOT-HRT-49a]], [[Harita 11 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-49|MOT-HRT-49]], [[Harita 12 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-49b|MOT-HRT-49b]], [[Harita 12 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-50a|MOT-HRT-50a]], [[Harita 12 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-50b|MOT-HRT-50b]], [[Harita 12 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-50|MOT-HRT-50]]
<!-- /yh:baglar -->
