# C kökü artıkları: sınıflama ve onay listesi (EKO-DSK-28)

Tarih: 2026-12-10. Durum: **A listesi karantinada (10/11)**, kesin silme bekliyor. `C:\mylog.log` yerinde kaldı (yönetici izni ister).
B ve C listelerine dokunulmadı.

Ölçüm: dosya dosya boyut ve son değişiklik tarihi. Kullanım denetimi: Windows hizmetleri, zamanlanmış görevler ve çalışan
süreçlerin komut satırlarında `C:\<ad>\` araması: **hiçbiri çıkmadı** (yalnız o anki durum). Ayrıca `C:\VAREZ-SIRKET\`
içinde `C:\AI`, `C:\tmp`, `actions-runner-varez-map`, `VarezPreservation` araması.

## A. Gereksiz görünen: karantinaya aday (toplam yaklaşık 0,03 GB)

| Yol | Boyut | Son değişiklik | Kanıt |
|---|---|---|---|
| `C:\AHCache` | 0 dosya | — | yalnız boş klasör |
| `C:\LocalAI` | 0 dosya | — | boş |
| `C:\stk` | 0 dosya | — | boş |
| `C:\yhw` | 3 txt | 2026-12-02 | `o1.txt`–`o3.txt`, geçici çıktı |
| `C:\mylog.log` | 194 bayt | 2026-07-03 | tek eski günlük |
| `C:\.live` | 0,02 GB, 84 dosya | 2026-10-29 | `xbow_preview_*` önizlemeleri |
| `C:\out` | 7 dosya | 2026-11-16 | `quest3_kask\v2`; köke yazılmış render çıktısı |
| `C:\projects` | 4 dosya | 2026-11-20 | `10-active\PRJ-20261120-tarama-kanal-testi`; aynı türden |
| `C:\reference` | 4 dosya | 2026-10-13 | `leon_mk2\preview` |
| `C:\references` | 4 dosya | 2026-11-08 | silah animasyon önizlemeleri |
| `C:\renders` | 0,01 GB, 6 dosya | 2026-10-01 | render PNG'leri |

`out`, `projects`, `reference`, `references`, `renders` için "yanlışlıkla köke yazıldı" bir çıkarımdır (BEYİN dersi:
Blender göreli render yolu); içlerindeki görsellerin başka yerde kopyası olup olmadığı denetlenmedi. Karantina geri alınır.

## B. Karar kişide

| Yol | Boyut | Not |
|---|---|---|
| `C:\actions-runner-varez-map` | 3,12 GB | harita için GitHub runner; hizmet kaydı ve çalışan süreç yok, son değişiklik 2026-07-30. İçinde kimlik dosyaları var (`.credentials*`, açılmadı); karantinaya taşınırsa onlar da taşınır |
| `C:\tmp` | 12,75 GB | 24 `.git` izi var. `varez-valhalla-mobile-build` 7,3 GB, harita verisi 1,7 GB, `msys64` 0,9 GB: EKO-DSK-6b'de bilerek bırakıldı. Bu maddede toptan taşınması önerilmez |

## C. Yerinde kalır

| Yol | Neden |
|---|---|
| `C:\AI` (51 GB) | `Varez Modelleme Agent\config\tools.json` `C:\AI\ComfyUI_windows_portable` yolunu kullanıyor |
| `C:\VAREZ` | çıktı alanı (`20-ciktilar`, R-104) |
| `C:\VarezPreservation` | koruma kopyaları (`production-baseline`, `acl-backup`) |
| `C:\VarezSecrets` | gizli; içine bakılmadı |
| `C:\VAREZ-SIRKET`, `C:\VAREZ_BACKUPS`, `C:\Projeler` | hedef yapı, yedekler; taşıması kendi maddelerinde |
| `C:\Arac`, `C:\sadpLog`, `C:\LocalStorage` | araç (PresentMon) ve uygulama günlükleri |
| `C:\inetpub`, `C:\PerfLogs`, sistem klasör ve dosyaları, `MSI`, `AMD`, `Riot Games` | Windows ya da kurulu programlar |

`C:\VAREZ-SIRKET-REVIEW-EXPORT` bu maddenin dışında: EKO-DSK-30.

## Soru ve durum

K-0855: **vekil** "Yalnız A listesi" dedi; kişi cevaplamadı. Kabul ölçütü kişinin onayını istiyor, eko-dsk kuralı işçinin
gerçek dosya taşımasını yasaklıyor: bu yüzden taşıma yapılmadı. Kişi A listesini onaylayınca aşağıdaki adımlar koşar.

## Onaydan sonra

1. Her onaylı klasör: sha256 manifesti, `C:\VAREZ_BACKUPS\karantina\<tarih>\<ad>\` altına taşıma
   (`motor/yolharitasi/eko/tasima.py`), geri alma komutu bu rapora yazılır.
2. Karantina aynı diskte: yer ancak kesin silmede açılır.
3. Kesin silme: 7 gün sonra, ayrı onayla.

## Engel: araç eksiği (2. deneme, 2026-12-10)

`tasima.karantinaya_al` taşıma işi için yazıldı: önce doğrulanmış bir hedef kopya ister, yalnız klasör alır. Kök
artıkları için kopya yok, `C:\mylog.log` de tek dosya. Bu yüzden onaydan sonra da doğrudan çağrılamaz. Gereken:
kopyasız karantina (manifest çıkar, aynı diskte yeniden adlandır, karantinada yeniden doğrula, tek dosyayı da al).
Bu kod işi ayrı madde olmalı; bu madde ona ve kişi onayına bağlı.

## Karantina yapıldı (2026-12-10 20:55)

Onay: kişi 2026-12-10 panelden maddeyi onayladı; kapsam K-0855 cevabı "Yalnız A listesi". Araç:
`tasima.artik_karantinaya_al` (EKO-DSK-32): kopyasız, aynı diskte yeniden adlandırma; taşımadan önce sha256 kaydı
yazılır, taşımadan sonra karantinadaki her dosya yeniden doğrulanır. Taşıma öncesi her öğenin son değişiklik tarihi
ölçümle aynıydı.

Yer: `C:\VAREZ_BACKUPS\karantina\2026-12-10\<ad>-<zaman>\<ad>`, kayıt yanında `<ad>-<zaman>.json`.

| Öğe | Kayıt | Dosya | Bayt |
|---|---|---|---|
| `C:\AHCache` | `AHCache-20261210205517.json` | 0 | 0 |
| `C:\LocalAI` | `LocalAI-20261210205517.json` | 0 | 0 |
| `C:\stk` | `stk-20261210205517.json` | 0 | 0 |
| `C:\yhw` | `yhw-20261210205517.json` | 3 | 255 572 |
| `C:\.live` | `.live-20261210205527.json` | 84 | 23 594 457 |
| `C:\out` | `out-20261210205527.json` | 7 | 3 737 860 |
| `C:\projects` | `projects-20261210205528.json` | 4 | 2 107 684 |
| `C:\reference` | `reference-20261210205528.json` | 4 | 2 055 191 |
| `C:\references` | `references-20261210205528.json` | 4 | 1 680 706 |
| `C:\renders` | `renders-20261210205528.json` | 6 | 5 543 466 |

Toplam 112 dosya, 38 974 936 bayt. Kaynak yolların hiçbiri artık yok (denetlendi).

**Taşınamayan:** `C:\mylog.log` (194 bayt). `WinError 5`: dosyada "Yüksek zorunlu düzey" etiketi var, normal kullanıcı
yazamaz. Yerinde kaldı; araç yarım kaydı ve boş klasörü geri aldı. Taşımak için yönetici PowerShell gerekir; değeri
194 bayt, ayrı iş açılmadı.

### Geri alma

Tek öğe (örnek `out`; kayıt adını tablodan değiştir):

```
cd C:\Projeler\yol-haritasi
$env:PYTHONPATH="motor"; py -3.12 -c "from pathlib import Path; from yolharitasi.eko.tasima import artik_geri_al; print(artik_geri_al(Path(r'C:\VAREZ_BACKUPS\karantina\2026-12-10\out-20261210205527.json')))"
```

`artik_geri_al` önce karantinadaki dosyaları kayda göre doğrular, sonra eski yerine taşır; eski yer doluysa durur.

### Kesin silme

En erken 2026-12-17, ayrı kişi onayıyla: yalnız yukarıdaki 10 `<ad>-<zaman>` klasörü ve kayıtları. Aynı dizindeki öteki
karantinalar (`FiveM-Dev-…`, `Quest3-Workspace-…` vb.) bu maddenin değil.
