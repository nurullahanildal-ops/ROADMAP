---
tur: fikir
id: F-0057
durum: yerlesti
kaynak: kisi
tarih: 2026-12-04
boyut: M
merdiven: 2
dogrulandi: evet
maddeler: mot-kos-100, mot-kos-100a, mot-kos-100b, mot-kos-100c, mot-kos-101, mot-kos-101a, mot-kos-101b, mot-kos-101c
ilerleme: 8/8
uygulandi: 2026-12-04
---
# F-0057 Tam otonom profil ve dış eylem kapısı

## Amaç

İç işler kişiye sorulmadan yürür; dış dünyaya giden her eylem (yayın, paylaşım, para, hesap, gönderim) tek onay sorusu olarak kutuya düşer, onaysız eylem yapılmaz, her eylem kayda girer.

## Kabul

- Madde alanı `dis_eylem:: yayin|paylasim|para|hesap|gonderim` olan madde onay olmadan otomatik yürümez; soru kutuya düşer (alıcı / hedef, tutar, içerik özeti tam metinle).
- Evet tek eylemi açar, onay yeniden kullanılmaz; hayır maddeyi bekletir, koşu bağımsız başka maddeyle sürer.
- İşçinin ayardaki dış eylem kalıbına uyan komutu onaysız reddedilir (fail-closed, kancada).
- Her dış eylem olay günlüğüne yazılır (tür, hedef, onay kimliği, sonuç) ve `yh yapilanlar` gösterir.
- `[kurallar] profil = "tam_otonom"`: iç işlerin hepsi otonom; kişiye yalnız dış eylem, gizli bilgi ve silme sorulur; gece koşusu soru bekleyince durmaz.

## Boyut gerekçesi

M: bir yeni madde türü + kapı, kancada bir red kuralı, kayıt ve bir ayar profili. Süzgeç, otonom kapsam ve kapılar hazır.

## İç tarama

- `onaytur.ertele` / `onaytur.onayli` (motor/yolharitasi/onaytur.py:88, :131): kişi onayı erteleme ve onay kaydı; tek kullanımlık dış eylem onayı buraya oturur.
- `sira.kapi(otomatik=True)` + `bekleme_nedeni` (TASARIM §26): otomatik koşu kapısı; dış eylem kapısı yeni neden olarak eklenir.
- `[kurallar] otonom_kapsam` / `her_zaman_sor` (`.yolharitasi.toml`, suzgec.py:36): profil bu iki listeyi doldurur.
- `kanca.py`: işçinin zararlı git komutlarını zaten reddediyor (MOT-KOS-50); dış eylem kalıbı aynı yerde.
- `olay.py`: olay günlüğü; eylem kaydı yeni olay türü.
- TASARIM §2.5: kişi kararı otomasyonu durdurmaz, madde bekler, iş başka maddeyle sürer.
- Kararlar: K-0257 (her dış eylemde tek onay; plan ve üretim otonom).

## Dış tarama

Merdiven 2'de durdu (kurulu kapılar yapıyor); dış tarama onay biçimi için yapıldı.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| humanlayer/humanlayer | 12996 | 2026-12-03 | Apache-2.0 | TypeScript | 2 | ilham | liste kaynağı: serbest; riskli araç çağrısından önce insan onayı |
| OpenHands/OpenHands | 94830 | 2026-12-03 | MIT | TypeScript | 1 | ilham | liste kaynağı: serbest; onay kipi: ajan eylemi onaysız yürümez |
| danielmiessler/LifeOS | 20726 | 2026-11-18 | MIT | TypeScript | 2 | ilham | liste kaynağı: serbest; gönderen / harcayan / yayınlayan adım insan onayı yoksa geçersiz, gönderimde fail-closed |

## Sorgular

- K-0256: yh deposunda yalnız dış ajan işleri.
- K-0257: dış eylem başına tek onay.

## Seçilen yol

İç yapı: madde türü + kapı + kanca + kayıt; onay sorusu F-0056 kutusundan telefona gider.

## Neden hazırı değil

Benzerler başka dilde ve kendi ajan çatılarına bağlı; yh'nin kapısı ve süzgeci zaten var, eksik yalnız dış eylem türü ve tek kullanımlık onay.

## Lisans

Yeni bağımlılık yok (standart kitaplık).

## Yapı taslağı

alan: MOT-KOS

- 1 Dış eylem kapısı
  - 1a `dis_eylem` madde türü: onaysız madde otomatik yürümez, soru kutuya, test | sade: Paylaşım, para, yayın gibi dışa giden işler kişi onaylamadan yapılmaz. | dosyalar: motor/yolharitasi/onaytur.py, motor/yolharitasi/sira.py, tests/test_dis_eylem_1a.py
  - 1b Kanca: işçinin dış eylem kalıbına uyan komutu onaysız reddedilir (ayarda kalıplar), test | sade: Ajan onay almadan dışarıya bir şey gönderemez, gönderirse komut durdurulur. | dosyalar: motor/yolharitasi/kanca.py, tests/test_dis_eylem_1b.py
  - 1c Tek onay: tam metinli soru (hedef, tutar, içerik özeti), evet tek eylemi açar, hayır maddeyi bekletir, test | sade: Kişi telefonda ne onayladığını tam görür; her onay tek iş içindir. | dosyalar: motor/yolharitasi/onaytur.py, tests/test_dis_eylem_1c.py
- 2 Kayıt ve profil | sonra: 1
  - 2a Eylem kaydı: her dış eylem olay günlüğüne, yapılanlarda görünür, test | sade: Dışarıya ne gittiyse sonradan tek listede görülür. | dosyalar: motor/yolharitasi/olay.py, motor/yolharitasi/yapilanlar.py, tests/test_dis_eylem_2a.py
  - 2b `profil = "tam_otonom"`: iç işler otonom, kişiye yalnız dış eylem / gizli / silme, gece koşusu soruda durmaz, test | sade: Tek ayarla yh kişiye yalnız gerçekten gereken soruları sorar. | dosyalar: motor/yolharitasi/ayar.py, motor/yolharitasi/suzgec.py, tests/test_profil_2b.py
  - 2c Belge: tasarım ve koşu başvurusu | sade: Profil ve dış eylem kuralı belgelerde. | dosyalar: docs/TASARIM.md, skills/yh/reference/kos.md

## Etki

F-0056'nın kutusuna dayanır (onay sorusu oradan telefona gider). Asistan projesinin platform bağlayıcıları (paylaşım, satış) her eylemde bu kapıdan geçer.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-100a|MOT-KOS-100a]], [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-100b|MOT-KOS-100b]], [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-100c|MOT-KOS-100c]], [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-100|MOT-KOS-100]], [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-101a|MOT-KOS-101a]], [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-101b|MOT-KOS-101b]], [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-101c|MOT-KOS-101c]], [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-101|MOT-KOS-101]]
<!-- /yh:baglar -->
