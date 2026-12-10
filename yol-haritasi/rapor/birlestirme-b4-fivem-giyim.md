# B4: GTA 5 FİVEM CLOTHİNG, FiveM-Dev içine (EKO-DSK-12)

Tarih: 2026-12-10. Durum: **kopyalandı** (K-0809, vekil: yalnız yeni dosya). Kaynak ve hedef sha256 eşit
(`3e1ef424…986b`). `clothing\` FiveM-Dev'de commit'lenmedi (git'te `??`); kaynak klasör yerinde duruyor.

## Ölçüm

- Kaynak: `C:\Projeler\GTA 5 FİVEM CLOTHİNG` (git yok, 4 dosya).
- Hedef: `C:\VAREZ-SIRKET\02-PROJELER\FiveM-Dev\clothing` (klasör henüz yok).

| Kaynak dosya | Bayt | Hedefte durumu |
|---|---|---|
| `FIVEM_RP_EXPANSION_PROMPT.md` | 11928 | aynı adlı dosya yok: tek taşınması gereken içerik |
| `FIVEM_SETUP_PROMPT.md` | 18766 | FiveM-Dev kökünde birebir aynısı var (sha256 eşit) |
| `CLAUDE.md` | 592 | yalnız yönlendirme notu; eski `C:\FiveM-Dev` yolunu gösteriyor |
| `.vscode/proje_duzeni.log` | 104 | kanca günlüğü, içerik değil |

## Öneri

Yalnız `FIVEM_RP_EXPANSION_PROMPT.md` dosyasını `clothing\` altına kopyala ve sha256 ile doğrula. Eski yol bilgisi
taşıyan `CLAUDE.md` kopyalanmaz (alt klasörde yanlış yönlendirme olur). Kaynak klasör yerinde kalır; silinmesi ayrı
onaydır (EKO-DSK-4a).

Geri alma: kopyalanan dosyayı ve boş `clothing\` klasörünü kaldırmak; kaynak değişmediği için kayıp olmaz.
