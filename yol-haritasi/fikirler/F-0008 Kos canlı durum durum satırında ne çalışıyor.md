---
tur: fikir
id: F-0008
durum: yerlesti
kaynak: kisi
tarih: 2026-11-27
boyut: M
merdiven: 2
dogrulandi: evet
maddeler: mot-kos-21, mot-kos-21a, mot-kos-21b, mot-kos-21c, mot-kos-21d
ilerleme: 5/5
uygulandi: 2026-11-27
---
# F-0008 Kos canlı durum: durum satırında ne çalışıyor

## Amaç

yh-kos çalışırken kişi hangi maddenin sürdüğünü, alt ajan olup olmadığını, sürücünün canlı olup olmadığını Claude Code durum satırında görür

## Kabul

- `kos sonraki` başlattığı maddeyi, modeli, yürütme yerini (bu sohbet / alt ajan / sürücü) ve başlangıç zamanını `_durum/kos_canli.json`a yazar; `kos kaydet` temizler; `kos sur` pid'i ve stream-json'dan son aracı + zamanı yazar (test).
- Dosyanın yaşı `[kos] oturum_sn`'yi geçerse ya da pid yaşamıyorsa bayat sayılır (test).
- `yh durum-satiri` Claude Code statusLine girdisini (stdin JSON) okur, tek satır basar: `kos ▶ MOT-GOR-2a · alt ajan sonnet · 6 dk · son: Bash`; sürücü öldüyse `kos ✖ durdu: <neden>`; kos yoksa `yh %60 · sıradaki X`. Ağ yok, hızlı (test).
- Kurulum statusLine ayarını kişiye sorarak ekler; var olan statusLine'ın üstüne yazmaz (test).
- `yh kos durum` aynı dosyadan sürücü canlı mı, şu anki madde ve süreyi basar (test).

## Boyut gerekçesi

M: 4 madde, `kos.py`, `cli.py`, `kur_kullanici.py` çevresinde; mevcut `yasiyor` (pid denetimi), `durum_metni`, olay günlüğü yeniden kullanılır. Yeni bağımlılık yok.

## İç tarama

- `yh sor benzer`: benzer kayıt yok.
- Var: `yh kos durum` (`kos.py` `durum_metni`): bağlam, bekleyen soru, sıradaki, son çıkış. Şu an çalışan madde, sürücü canlı mı, alt ajan var mı yok.
- Var: `yasiyor(pid)` (`kos.py`), `_durum/kos_devret.log`, `olaylar.jsonl` (`kos_sur_tur`, `kos_sur_bitti`), sürücü `stream-json` okuyor (MOT-KOS-12).
- Kullanıcı ayarında statusLine yok (2026-11-27), çakışma yok.
- İlgili: MOT-KOS-20e telefon bildirimi (durunca), MOT-GOR-2 soy ağacı grafiği (canlı vurgu MOT-GOR-2 altına eklenir, K-0038).
- Kişi kararı K-0041: durum satırı + soy ağacında canlı vurgu.

## Dış tarama

Merdiven 2'de durdu: Claude Code `statusLine` (komut, stdin JSON, tek satır çıktı) platformda var; dış tarama gerekmez.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

Yok (platform özelliği).

## Seçilen yol

Platformun statusLine özelliğini kullan; motor yalnız küçük bir canlı durum dosyası tutar ve onu tek satıra çeviren komut verir. Aynı dosya `yh kos durum` ve soy ağacı eklentisinin canlı vurgusu (MOT-GOR-2) tarafından okunur.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-KOS

- 1 Kos canlı durum: durum satırında hangi madde, kim yürütüyor, sürücü canlı mı (F-0008)
  - 1a Canlı durum dosyası _durum/kos_canli.json: kos sonraki yazar (madde, model, yürütme yeri, başlangıç), kaydet temizler, sur pid ve son aracı yazar; bayatlık denetimi (test)
  - 1b yh durum-satiri: statusLine için tek satır (kos ▶ madde · alt ajan model · süre · son araç / kos ✖ durdu / yh yüzde · sıradaki); ağ yok, hızlı (test)
  - 1c Kurulum: kur_kullanici.py statusLine ayarını kişiye sorarak ekler, var olanın üstüne yazmaz (test)
  - 1d yh kos durum aynı dosyayı kullanır: sürücü canlı mı, şu anki madde, süre (test)

## Etki

- MOT-GOR-2'ye canlı vurgu alt maddesi eklenir (2g), 1a'ya bağlı.
- `~/.claude/settings.json` kişi onayıyla değişir (proje dışı yazım, kişiye sorulur).

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-21a|MOT-KOS-21a]], [[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-21b|MOT-KOS-21b]], [[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-21c|MOT-KOS-21c]], [[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-21d|MOT-KOS-21d]], [[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-21|MOT-KOS-21]]
<!-- /yh:baglar -->
