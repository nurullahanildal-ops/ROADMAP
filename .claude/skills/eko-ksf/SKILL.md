---
name: eko-ksf
description: >
  Ekosistem keşif (FAZ 0) işleri için rehber. EKO-KSF maddeleri C diski metadata envanteri,
  proje kaydı (.yolharitasi.toml), plan eşlemesi ve ekosistem önlemlerini kapsar.
  Bir EKO-KSF maddesi yürütülürken kullan.
---

# eko-ksf: ekosistem keşif (FAZ 0)

FAZ 0 Keşif ve ana plan (F-0072, TASARIM §32). C diski ve projeler yalnız metadata ile
envanterlenir; projeler yh'ye motor olarak bağlanır; mevcut proje planları ekosistemle eşlenir.
İçerik okunmaz — salt okuma.

## 1. Yer bul (keşif)

Büyük dosyalar bütün okunmaz: `grep -n` ile yer bul, en çok 60 satır `sed -n`.

| Konu | Kod | Test |
|---|---|---|
| C disk tarama | `motor/yolharitasi/envanter.py` | `tests/test_envanter.py` |
| Araç envanter | `motor/yolharitasi/arac_envanter.py` | `tests/test_arac_envanter_71b.py` |
| Proje kaydı / çözme | `motor/yolharitasi/proje.py` | `tests/test_proje.py`, `test_proje_gorunum.py` |
| CLI `yh eko tara` | `motor/yolharitasi/cli.py` ~848. satır | — |
| Raporlar | `yol-haritasi/rapor/` | — |
| Proje bağı | `.yolharitasi.toml` | — |
| Tasarım referansı | `docs/TASARIM.md §32` | — |

## 2. CLI komutları

```
yh eko tara [<dizin>]                        # metadata tarar (varsayılan: C:\)
yh eko tara --ozet                            # yalnız özet
yh eko tara --ozet --json                     # JSON özet
yh proje liste                                # kayıtlı projeleri göster
yh proje ekle <yol> [--ad <ad>] [--takma <t>]  # projeyi .yolharitasi.toml'a ekle
yh proje tara [<klasör>]                      # klasörde yh projelerini bul (salt okur)
yh proje coz "<metin>"                        # metinden hedef motoru bul
```

## 3. Madde türleri

| Tür | Tipik dosyalar | Test yaklaşımı |
|---|---|---|
| Envanter komutu | `envanter.py`, `cli.py` | `test_envanter.py` birim testleri |
| Rapor üretme | `yol-haritasi/rapor/` | dosya varlığı + içerik spot kontrol |
| Proje kaydı | `.yolharitasi.toml` | `test_proje.py` veya `yh proje liste` çıktısı |
| Önlem (ders→kod) | ders kaynak dosyası + hedef modül | etkilenen modülün test dosyası |

## 4. Güvenlik ve kısıtlamalar

- **İçerik yasak**: `envanter.py` yalnız metadata okur; dosya içeriğini açma, yalnız isim / boyut / mtime.
- **Junction / symlink**: `envanter.py::_junction_mi` bunları atlar (path traversal koruması); yeni madde bu davranışı bozmamalı.
- **Salt okuma**: envanter ve rapor adımlarında dizine yazma yapma.
- **Kişisel yol**: rapora ve `.yolharitasi.toml`'a ev dizini / makineye özgü mutlak yol yazılmaz.
- **C:\VAREZ-SIRKET**: Bu dizinde `.git` olmadığı denetlenir; taramada doğru atlanmalı.

## 5. Ortak tuzaklar (geçmiş işlerden)

- `yh eko tara C:\` Windows ortamında yavaş olabilir; alt dizinle kısıtlayarak test et.
- Raporlar `yol-haritasi/rapor/` altına gider (commit edilir); makineye özgü yol içermemeli.
- `yh proje ekle` yalnız `.yolharitasi.toml`'a yazar; projenin CLAUDE.md veya koduna dokunmaz.
- Önlem maddeleri `motor/` modülünü veya testini değiştirir; `yol-haritasi/alanlar/` değişmez.
- `ekip al sina` ayrık iş ağacında yanıltıcı KIRIK verebilir — sina geçici dalda açılır (EKO-KSF-5).

## 6. Test

Etkilenen test dosyaları:

```
py -3.12 -m unittest tests.test_envanter tests.test_arac_envanter_71b -v 2>&1 | tail -5
py -3.12 -m unittest tests.test_proje tests.test_proje_gorunum -v 2>&1 | tail -5
```

Lint + tip (her madde sonunda):

```
uvx ruff check .
uvx --python 3.12 mypy motor
# yukarıdaki os error 4551 verirse (Uygulama Denetimi mypy.exe'yi engeller):
uvx --python 3.12 --from mypy python -m mypy motor
```
