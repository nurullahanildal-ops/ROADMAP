# Ortak varlıklar ve referanslar (EKO-DSK-3e)

Tarih: 2026-12-10. Madde: EKO-DSK-3e. Makine: masaüstü. Yalnız okundu: hiçbir dosya taşınmadı, silinmedi, kopyalanmadı.
Plan: [c-diski-duzen-plani.md](c-diski-duzen-plani.md). Kural (TASARIM §32): `03-ORTAK-VARLIKLAR` kopya tutmaz.

## 1. Ölçüm

| Yer | Boyut | Dosya | İçerik | Git |
|---|---|---|---|---|
| `Documents\3D-PROJELER\_ORTAK` | 69 MB | 85 | LOGO, BEYIN | yok |
| `C:\VAREZ-SIRKET\02-PROJELER\FiveM-Dev\references` | 385 MB | 1063 | anim, blend, silah modelleri | depoda, git'in dışında (ignore) |
| `C:\reference` | 2,0 MB | 4 | `leon_mk2\preview` görüntüleri (2026-10-13) | yok |
| `C:\references` | 1,7 MB | 4 | `anim_sheet`, `weapons_zombie` önizleme görüntüleri | yok |
| `C:\projects` | 2,1 MB | 4 | tarama kanalı render görüntüleri (2026-11-20) | yok |

## 2. Tek asıl yer önerisi

| Varlık | Asıl yer | Neden |
|---|---|---|
| `_ORTAK` (logo, beyin) | **yerinde kalır** | `~\.claude\CLAUDE.md` ve hook mutlak yolla çağırıyor; taşımak 3D projelerini kırar |
| FiveM referansları | `02-PROJELER\FiveM-Dev\references` | yalnız o projenin; ortak değil |
| `C:\reference`, `C:\references`, `C:\projects` | ortak varlık **değil** | sürücü köküne düşmüş görüntüler (BEYİN `blender-goreli-render-yolu`: `C:\projects` kesin; öteki ikisi aynı hata olabilir) |
| `~\.cache\huggingface` | yerinde kalır | araç önbelleği |
| `03-ORTAK-VARLIKLAR\README.md` | yalnız gösterge | `_ORTAK` satırı eklenebilir (bu maddede yazılmadı) |

- `C:\references` altındaki 4 dosyanın FiveM-Dev'de aynı adlısı yok ya da içeriği farklı: kopya sayılıp silinemez.
- Üç kök klasör EKO-DSK-4a temizlik listesine aday; silme ayrı kişi onayı ister.

## 3. Plan tablosunda 3e'ye yazılan öteki iki iş

| Kaynak | Durum |
|---|---|
| `C:\VAREZ-SIRKET-REVIEW-EXPORT` (1926 izlenen dosya, 28 MB, temiz, `origin/main` ile eşit) | taşınmadı; gerçek taşıma kişi onayı ister, ayrı madde |
| `~\.lmstudio\models` (Gemma, 6,7 GB) | EKO-DSK-14 (iki sunucu tek `80-SERVIS\llm`) |

`90-YEDEKLER\README.md` "burada kopya tutulmaz" diyor; inceleme kopyası oraya taşınacaksa README de güncellenir.

## 4. Yolda görülen

`3D-PROJELER\OpenSCAD-Motorparcasi\reference` klasörü boş. Araçlar (`tools\car_patch.py`, `glass_fit.py`) oradan
`leon_mk2\...` dosyaları bekliyor; `leon_exterior_ref.stl` `3D-PROJELER` altında hiç yok. Sebebi bilinmiyor; o projede
araçlar yeniden koşulacaksa önce referans verisi bulunmalı.
