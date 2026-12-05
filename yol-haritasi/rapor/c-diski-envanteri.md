# C diski metadata envanteri (EKO-KSF-2a)

Tarih: 2026-12-06. Kaynak: F-0072. Madde: EKO-KSF-2a.

## Tarama

Komut: `yh eko tara C:\`  
Yöntem: yalnız metadata — içerik okunmadı; junction ve symlink atlandı.

## Projeler

| Ad | Kök | İşaretler | Öge | Son değişim |
|---|---|---|---|---|
| Doublepc | `C:\Projeler\Doublepc` | .git · .yolharitasi.toml | 7 | 2026-12-04 00:57 |
| yol-haritasi | `C:\Projeler\yol-haritasi` | .git · .yolharitasi.toml · CLAUDE.md | 32 | 2026-12-06 01:16 |

Atlanan: 4 klasör (junction/symboik bağ ya da erişim engeli).

## Proje notları

**Doublepc**
- Amaç: iki Windows bilgisayarı tek klavye-mouse ile kullanmak; CPU/GPU'ları VAREZ ajanlarına sunan merkez+işçi altyapısı.
- Yolharitası bağlantısı var (`.yolharitasi.toml`), CLAUDE.md yok.
- Alt dizinler: `araclar/`, `laptop/`, `masaustu/`, `raporlar/`, `yol-haritasi/`

**yol-haritasi**
- Amaç: yh motoru ve yol haritası skill'i.
- CLAUDE.md, .yolharitasi.toml ve .git mevcut.

## C:\Projeler dizini genel görünüm

```
C:\Projeler\
  BENIOKU.txt          — çalışma klasörü notu
  Doublepc\            — proje (git + toml)
  yh-cikti\            — çıktı/log klasörü (git dışı)
  yol-haritasi\        — proje (git + toml + CLAUDE.md)
```

`yh-cikti\` git deposu değil, çıktı/log klasörü.

## Mevcut yoldan hedef yapıya fark

TASARIM §32 hedef yapısı `C:\VAREZ-SIRKET\` altında:

| Hedef yol | Şu an |
|---|---|
| `00-YOL-HARITASI\ROADMAP\` | `C:\Projeler\yol-haritasi\` |
| `02-PROJELER\Doublepc\` | `C:\Projeler\Doublepc\` |
| `C:\VAREZ-SIRKET\` kök (git yok) | Yok — geçiş EKO-KSF-3 ve sonrası |

Taşıma sırası EKO-KSF-3 ve ilerideki fazlara bırakıldı. Bu rapor mevcut durumu belgeler.

## Özet

Toplam: 2 proje · işaretçi: .git=2, .yolharitasi.toml=2, CLAUDE.md=1 · atlanan: 4 klasör  
Her iki proje yh'ye `.yolharitasi.toml` ile kayıtlı; ek bağlama adımı gerekmez.
