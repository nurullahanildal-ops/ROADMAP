---
name: eko-byn
description: >
  Paket kodu `EKO-BYN-` ile başlayan bir yol haritası maddesi (ekosistem FAZ 4 ortak beyin
  ve beceriler) yürütülürken kullan.
---

# eko-byn: ortak beyin ve beceriler (FAZ 4)

Genel ve proje beyinleri, skill / MCP / kanca / ajan envanteri, yetenek yayını, ders kapsamı.

## 1. Yer bul

`grep -n` ile yer bul, en çok 60 satır `sed -n`.

| Konu | Kod | Test |
|---|---|---|
| Proje beyni şablonu, denetim | `motor/yolharitasi/eko/beyin.py` | `tests/test_eko_beyin.py` |
| Envanter, yineleme, kanca raporu, ajan eşlemesi, arama | `motor/yolharitasi/eko/yetenek.py` | `tests/test_eko_yetenek.py` |
| Yetenek şeması ve yayını | `yetenek.py` (`yetenek_dogrula`, `yayimla`, `sec`) | `tests/test_eko_yetenek_yayin.py` |
| `yh eko beyin` / `yetenek` | `motor/yolharitasi/cli.py` | `tests/test_eko_yetenek_yayin.py` |
| Ders kapsamı | `motor/yolharitasi/kalip.py` | `tests/test_ders_kapsam.py` |
| Genel beyin metni | `eko/beyin/GENEL.md` (en çok 150 satır) | — |
| Ajan → beceri eşlemesi | `yol-haritasi/eko/ajanlar.toml` | `tests/test_eko_yetenek.py` |

Madde notu iki parçadır: `yol-haritasi/alanlar/Ekosistem/FAZ 4 Ortak beyin ve beceriler*.md`.
Maddeyi `yh goster <ID>` ile oku.

## 2. Komutlar

```
yh eko beyin denetle [--json]                 # kayıtlı projelerin CLAUDE.md raporu, yazmaz
yh eko beyin sablon                           # proje beyni şablonu
yh eko yetenek ara "<metin>" [--json]         # yalnız hazır yetenekler
yh eko yetenek yayimla <id> --surum X [--karar K-…]
```

## 3. Değişmeyen kurallar (koddan)

- **Kayda yol girmez:** envanter ve raporlarda yalnız ad, kapsam, olay; dosya yolu ve kanca komutu yazılmaz (K-0403).
- **Salt öneri:** yineleme ve kanca raporu hiçbir aracı silmez, ayar dosyasını değiştirmez.
- **Yayın alt klasörde:** `<harita>/eko/yayin/`; `eko/*.toml` katalogları bu dosyaları okumaz.
- **Yayımlanan değişmez:** `<id>@<sürüm>.toml` bir kez yazılır. Çağıran yeteneği yalnız `sec` ile alır.
- **Ajan eşlemesi:** pakete yalnız kurulu skill / MCP adı girer.

## 4. Başka depo gerektiren işler

- Başka projenin CLAUDE.md dosyasına yazılmaz: fark önerisi `yol-haritasi/rapor/` altına gider.
- `C:\VAREZ-SIRKET\CLAUDE.md` bu deponun dışında ve korunan yoldur: önce fark, onaydan sonra yazım.
- Genel beynin yüklendiği yalnız ölçümle söylenir (`claude -p`, ilgili çalışma dizininden). Üst klasördeki
  dış `@` içe aktarma, onay verilmemiş alt projede yüklenmeyebilir.

## 5. Tuzaklar (geçmiş işlerden)

- `yh eko` alt komutuna seçenek eklerken `dest` adı üst ayrıştırıcıyla çakışabilir (`--surum` vakası).
- Proje klasörü ayardan bulunur (`[[motor]]`, yoksa `[eko] projeler_koku`); sabit yol ekleme.
- `ajanlar.toml` ya da skill değişince `grafik.json` güncellik testi düşebilir: grafiği yeniden üret.

## 6. Lint ve tip

```
uvx ruff check .
uvx --python 3.12 mypy motor
# os error 4551 (Uygulama Denetimi):
uvx --python 3.12 --from mypy python -m mypy motor
```
