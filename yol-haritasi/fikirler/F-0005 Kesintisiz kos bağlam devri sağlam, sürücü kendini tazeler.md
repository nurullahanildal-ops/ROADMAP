---
tur: fikir
id: F-0005
durum: yerlesti
kaynak: kisi
tarih: 2026-11-26
boyut: L
merdiven: 1
dogrulandi: evet
maddeler: mot-kos-20, mot-kos-20a, mot-kos-20b, mot-kos-20c, mot-kos-20d, mot-kos-20e, mot-kos-20f, mot-kos-20g
ilerleme: 8/8
uygulandi: 2026-11-27
---
# F-0005 Kesintisiz kos: bağlam devri sağlam, sürücü kendini tazeler, uyku engeli, telefon bildirimi

## Amaç

Kişi yokken /yh-kos plan bitene ya da kişi gerekene kadar durmasın; bağlam doğru yerde (madde sınırında) yeni oturuma geçsin, sürücü kendi kodu değişince tazelensin, bilgisayar uyumasın, durunca telefona haber gitsin

## Kabul

- Bağlam ≥ eşik yalnız madde sınırında (kaydet sonrası) devre yol açar; devirden sonra her madde yeni `claude -p` oturumunda (bağlam her madde sıfır).
- Sürücünün kendi oturumları ve başka sohbetler `/yh-kos`u yanlış `DEVRET`e düşürmez (test).
- Motor kodu değiştiren madde sonrası sürücü yeni kodla sürer (test).
- Ölü sürücü kaydı `--zorla` istemez (test).
- Sürücü çalışırken Windows uykuya geçmez; bitince engel kalkar (test: sahte çağrı).
- Hazır madde kalmayınca rapor + dur (K-0033); durunca ve soru açılınca ntfy bildirimi (K-0035), konu yoksa sessiz (test: sahte gönderici).
- Kurulu `/yh-kos` komutu depodakiyle aynı ya da kurulum eskiyi bildirir (test).

## Boyut gerekçesi

L: 7 küçük madde, hepsi `kos.py` / `kanca.py` / `kur_kullanici.py` çevresinde; mimari değişmez (sürücü zaten var, MOT-KOS-10/17/18/19).

## İç tarama

- Var: `kos devret` + `kos sur` (MOT-KOS-10, 17): bağlam eşiğinde zincir ayrı süreçte sürer, her madde yeni oturum. `/clear` kendi kendine yapılamaz; doğru yol bu, yenisi kurulmaz.
- Devir zaten madde sınırında: `kos sonraki` döngü başında, `kaydet` sonrası çağrılır.
- Açık ilgili maddeler: MOT-KOS-2 (askıda), MOT-KOS-3 (başka oturumdan kalan baglam.json), MOT-KOS-9 (ölçüm abartılı), MOT-KOS-13 (gece dalı, kişi sorusu).
- 2026-11-26 gözlem 1: `baglam.json` oturumu `0186c4a6…` (sürücünün `claude -p` alt oturumu ya da başka sohbet) yazdı; taze sohbet %81/%100 görüp yanlış `DEVRET` aldı. `baglam_oku` oturum kimliğine bakmıyor.
- Gözlem 2: sürücü MOT-KOS-19'u (soru açılınca durma) aynı koşuda kapattı, ama eski kodla sürdüğü için MOT-KOS-13 sorusunda durdu (`kos_sur_bitti` 23:23).
- Gözlem 3: `devret` ölü sürücüde `ZATEN SÜRÜYOR` der (pid denetimi yok).
- Gözlem 4: `~/.claude/commands/yh-kos.md` depodaki `commands/yh-kos.md`den eski (DEVRET yok, "/clear + /yh-kos" der); `kur_kullanici.py` var olanı atlıyor.

## Dış tarama

Merdiven 1'de durdu (projede var); dış tarama gerekmez.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

Yok (iç tarama).

## Seçilen yol

Mevcut sürücüyü sağlamlaştır: bağlam ölçümünü oturuma bağla, sürücüyü kod değişince yeniden başlat, pid denetimi, uyku engeli (ctypes `SetThreadExecutionState`, stdlib), ntfy bildirimi (urllib, stdlib; konu `[kos] ntfy_konu`, iletide proje kodu / kişisel bilgi yok), kurulum eski komutu bildirsin. Bekçi görevi yok (K-0034).

## Neden hazırı değil

Sürücü projede var; eksikler küçük ve projeye özgü. ntfy hazır servis olarak kullanılır (istemci yazılmaz, tek HTTP POST).

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-KOS

- 1 Kesintisiz kos: kişi yokken plan bitene ya da kişi gerekene kadar sürer (F-0005)
  - 1a Bağlam ölçümü oturuma bağlı: sürücü alt oturumları (YH_KOS_SURUCU=1) baglam.json yazmaz; SessionStart yeni oturumda sıfırlar; MOT-KOS-3'ü kapatır (test)
  - 1b Sürücü kendini tazeler: tur sonunda motor kodu değiştiyse kos sur yeni süreçte yeniden başlar, eski kodla sürmez (test)
  - 1c Ölü sürücü: devret son kos_devret pid'i yaşamıyorsa kos_sur_bitti yazıp yeniden başlatır, --zorla gerekmez (test)
  - 1d Uyku engeli: kos sur çalışırken Windows sistem uykusu SetThreadExecutionState ile engellenir, bitince bırakılır (test: sahte çağrı)
  - 1e Telefon bildirimi: kos sur durunca ve soru açılınca ntfy konusuna kısa ileti; konu [kos] ntfy_konu, yoksa sessiz; ağ kişi onayıyla (test: sahte gönderici)
  - 1f Hazır madde kalmayınca rapor + dur (K-0033): gece_raporu ilk satırı bekleyen soru sayısı ve ilk soru (test)
  - 1g Kurulum eski komutu bildirir: kur_kullanici.py kurulu commands/yh*.md depodakinden farklıysa listeler, üstüne yazmaz (test)

## Etki

Kişi yokken zincir yanlış devirde, eski kodda, ölü kayıtta ya da uykuda durmaz; durduğunda kişi haberdar olur. Tek bekleme nedeni kişi kararı kalır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 10 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-59|MOT-KOS-59]], [[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-20a|MOT-KOS-20a]], [[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-20b|MOT-KOS-20b]], [[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-20c|MOT-KOS-20c]], [[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-20d|MOT-KOS-20d]], [[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-20e|MOT-KOS-20e]], [[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-20f|MOT-KOS-20f]], [[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-20g|MOT-KOS-20g]], [[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-20|MOT-KOS-20]]
<!-- /yh:baglar -->
