# Sınıflandırma ve hedef önerisi (EKO-KSF-2b)

Tarih: 2026-12-06. Kaynak: F-0072. Madde: EKO-KSF-2b.  
Girdi: `yol-haritasi/rapor/c-diski-envanteri.md` (EKO-KSF-2a).

## Bulunan öğelerin sınıflandırması

| Öğe | Tür | İşaretler |
|---|---|---|
| `C:\Projeler\yol-haritasi\` | Proje | .git · .yolharitasi.toml · CLAUDE.md |
| `C:\Projeler\Doublepc\` | Proje | .git · .yolharitasi.toml |
| `C:\Projeler\yh-cikti\` | Çıktı klasörü | git yok |
| `C:\Projeler\BENIOKU.txt` | Not dosyası | — |
| 4 atlanan klasör | Bilinmiyor | junction/symlink ya da erişim engeli |

**Proje:** git deposu ve `.yolharitasi.toml` birlikte varsa.  
**Çıktı klasörü:** git dışı, motor çıktısı ya da geçici log içeriyor.  
**Bilinmiyor:** junction/symlink atlandı; EKO-DSK fazında ayrıca incelenir.

## Hedef yapıya eşleme (TASARIM §32)

Hedef kök: `C:\VAREZ-SIRKET\` (git deposu değil).

| Şu an | Hedef yol | Durum | Önce yapılacak |
|---|---|---|---|
| `C:\Projeler\yol-haritasi\` | `C:\VAREZ-SIRKET\00-YOL-HARITASI\ROADMAP\` | Taşınacak | EKO-DSK fazı |
| `C:\Projeler\Doublepc\` | `C:\VAREZ-SIRKET\02-PROJELER\Doublepc\` | Taşınacak | EKO-DSK fazı |
| `C:\Projeler\yh-cikti\` | `C:\VAREZ\20-ciktilar\` (R-104) | Taşınacak | EKO-DSK fazı |
| `C:\Projeler\BENIOKU.txt` | Hedef yok | Silinecek / taşınacak | Kişi kararı |
| — | `C:\VAREZ-SIRKET\01-VAREZ-MOTORU\` | Yok — oluşturulacak | EKO-VRZ fazı |
| — | `C:\VAREZ-SIRKET\04-INDEKS\` | Yok — oluşturulacak | EKO-IDX fazı |
| — | `C:\VAREZ-SIRKET\80-SERVIS\gitea\` | Yok — oluşturulacak | EKO-GIT fazı |

## Projeler ve yh bağlantısı

Her iki proje `.yolharitasi.toml` ile kayıtlı; ek bağlama adımı gerekmez (EKO-KSF-3 kapsam dışında).

| Proje | yh bağlantısı | CLAUDE.md |
|---|---|---|
| yol-haritasi | Var | Var |
| Doublepc | Var | Yok — EKO-CKR fazında şablondan oluşturulur |

## Taşıma sırası ve kurallar (TASARIM §32)

Taşıma EKO-DSK fazında (FAZ 6, sira 5) gerçekleşir; bu faz EKO-GIT (sira 2) ve EKO-KTL (sira 3) kapandıktan sonra başlar.

Taşıma adımları (tasarım kuralı):
1. Yedek → doğrula → robocopy → hash kontrolü
2. Yol düzelt → çalıştır → test → git log eşit
3. Eski kaynak yerinde kalır; silme kişi onayıyla yapılır.

## Özet

- 2 proje bulundu, ikisi de yh'ye bağlı.
- Mevcut `C:\Projeler\` yapısı geçici; hedef `C:\VAREZ-SIRKET\` altında.
- Taşıma EKO-DSK fazına kadar yapılmaz; bu rapor mevcut → hedef eşlemesini belgeler.
- 4 atlanan klasör junction/symlink olabilir; EKO-DSK'da ayrıca incelenir.
- `BENIOKU.txt` hedefsiz; kişi kararı gerekir.
