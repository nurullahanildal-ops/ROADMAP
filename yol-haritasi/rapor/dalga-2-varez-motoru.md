# Dalga 2: Varez Şirket → 01-VAREZ-MOTORU (EKO-DSK-3c)

Tarih: 2026-12-10. Onay: kişi K-0821 (panel). Plan: [EKO-DSK-3c planı](../planlar/EKO-DSK-3c-dalga-2-varez-şirket-→-01-varez-motoru.md).

Sonuç: VAREZ artık `C:\VAREZ-SIRKET\01-VAREZ-MOTORU` yerinden çalışıyor. Beş birim (lmstudio, gateway, night, voice, jarvis)
ayakta, `ops health` 13 geçti, 3 uyarı, 0 hata. Eski klasör `C:\Projeler\Varez Şirket` yerinde duruyor, silinmedi.

## Yöntem değişti: ad değiştirme yerine doğrulamalı kopya

Plan tek adımda ad değiştirme diyordu. Denendi, Windows "Erişim engellendi" (WinError 5) verdi, kaynağa dokunulmadı.
Sebep: Windows Gezgini (`explorer.exe`) `runtime\atolye\inbox` klasöründe izleme tanıtıcısı tutuyordu. Gezgini yeniden
başlatma izni çıkmadı. Onun yerine 1. dalgadaki yöntem kullanıldı (`tasima.kopyala`): yedek + hedefe kopya, üç yerde ağaç özeti.
Planın kopyaya karşı çıkma sebebi (76 GB) artık yok: 64 eski zip EKO-DSK-19'da `C:\VAREZ_BACKUPS\varez`'e taşınmıştı, klasör 4 GB.

## Ölçüm

| Ne | Değer |
|---|---|
| Dosya | 49 354, 3,95 GB, bağlantı (junction) 0, okunamayan 0 (servisler durunca) |
| Ağaç sha256 | `40cb5311fd80…` kaynak = yedek = hedef |
| git | `git log --all` (386 satır), `git status` (73 satır), HEAD `3903da4` eski ve yeni yerde birebir eşit |
| VAREZ testleri | `tests.test_security_backup` + `tests.test_ops_supervisor`: 59/59, yeni yerde |
| Sürüm kapısı | `ops gate`: OK, 7 ölçümün 7'si SAME |

## Yapılanlar (sırayla)

1. Önce güvence (`C:\VAREZ_BACKUPS\varez\tasima-2026-12-10\`): `git bundle --all` (verify geçti), 73 commit'siz dosyanın
   arşivi (`kirli-dosyalar.tgz`), `git log` / `git status` / HEAD dökümü, üç görevin XML'i (`gorev-once-*.xml`).
2. Durdurma: üç görev devre dışı, `ops stop`. Bütün VAREZ süreçleri 3 saniyede kapandı.
3. Manifest (duran ağaçtan): `varez-sirket.manifest.json`. Kopya: hedef + yedek `C:\VAREZ_BACKUPS\tasima\2026-12-10\Varez Şirket`.
4. Yollar yeni yere çevrildi:
   - Görevler: `VAREZ Supervisor`, `VAREZ Operator Runner`, `VAREZ R-028 sabah devam` (komut, argüman, çalışma klasörü).
     Supervisor argümanındaki tırnaklar kaldırıldı; `ops status` artık "installed" diyor (VAREZ'in kaydedeceğiyle aynı).
   - Masaüstü kısayolları: `VAREZ.lnk`, `VAREZ JARVIS.lnk`, `VAREZ Claude.lnk` (hedef, klasör, simge).
   - Claude hafıza klasörü `c--Projeler-Varez--irket` → `C--VAREZ-SIRKET-01-VAREZ-MOTORU` kopyalandı (348 öğe), eskisi duruyor.
   - Proje içi: ayar ve betiklerde eski yol yok (yalnız testler, eski bir taşıma aracı ve bir yorum satırı; tarihçe olarak kaldı).
     `.venv` taşındıktan sonra çalışıyor (`package = false`, sabit yol yok); `uv sync` gerekmedi, ağ kullanılmadı.
   - yh tarafı: `projeler.toml` ve `.yolharitasi.toml` yol tutmuyor, değişiklik yok.
5. Başlatma: görevler açıldı, `ops start`. `night` ve `voice` "sürüm kapısı ölçülmedi" diye bekledi; `ops gate` OK verdi, kalktılar.

## Sürüm kapısı neden düştü

VAREZ kapı anahtarına değerlendirme klasörünün mutlak yolunu katıyor (`config_digest` içinde `baseline_dir`). Bu yüzden her
taşıma kapıyı düşürür. Ayrıca kod özeti 4 Aralık ölçümünden farklıydı (EKO-DSK-19 yaması commit'siz duruyor): eski yerde de
yeniden başlatılsaydı aynı engel çıkardı. Çözüm VAREZ'in kendi yolu: `varez ops gate`.

## Açık kalanlar

- **Push yapılmadı.** 219 commit yalnız yerelde ve `bundle`'da (işçiye ağ ve push yasak). Kişi ya da ayrı iş: `git push origin --all`.
- **Eski klasör** `C:\Projeler\Varez Şirket` duruyor (.venv'i ile). Elle başlatılırsa ikinci bir VAREZ kalkar: kullanılmamalı.
  Karantina yalnız kişi onayıyla (EKO-DSK-4).
- `~/.claude.json` içindeki eski proje kaydı zararsız, dokunulmadı.
- Masaüstünde `VAREZ Atölye.lnk` ve `Voice Control.lnk` hâlâ eski `C:\Projeler\...` yollarını gösteriyor (önceki dalgalar).

## Geri dönüş

Görevleri `gorev-once-*.xml`'den geri yükle, kısayolları eski yola çevir, eski klasörden `ops start`. Eski klasör manifestle aynı
(kopya sonunda yeniden doğrulandı); `bundle` ve yedek kopya ikinci güvence.
