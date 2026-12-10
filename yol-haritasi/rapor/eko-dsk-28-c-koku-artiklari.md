# C kökü artıkları: sınıflama ve onay listesi (EKO-DSK-28)

Tarih: 2026-12-10. Durum: **yarım**. Yalnız okundu; hiçbir şey taşınmadı, silinmedi. Taşıma kişinin klasör listesini
onaylamasını bekliyor (maddedeki `onay` satırı klasör adı içermiyor).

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
