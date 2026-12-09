---
name: eko-ckr
description: >
  yol-haritasi deposunda «eko-ckr» iş türü (FAZ 3 ortak sözleşmeler ve çekirdek) için çalışma rehberi: ekosistem kayıt
  şeması, proje ve makine kaydı, grafik ve etki sorgusu, koordinatör, şirket haritası, harita kökü / kod kökü ayrımı.
  Yalnız paket kodu `EKO-CKR-` ile başlıyorsa kullan.
---

# eko-ckr: ortak sözleşme ve çekirdek işleri

Amaç (F-0075): sonraki fazların dayanacağı şema, kayıt, grafik ve dağıtım kuralı. Buradaki bir alan adı ya da biçim
değişirse okuyan her yer etkilenir; önce okuyanı bul.

## 1. Yer bul

| Konu | Kod (`motor/yolharitasi/`) | Test (`tests/`) |
|---|---|---|
| Kayıt şeması, biçim göçü | `eko/sema.py` | `test_eko_sema.py`, `test_eko_katalog.py` |
| Proje / makine kaydı, `yh eko proje` | `eko/katalog.py`, `cli.py` | `test_eko_katalog.py`, `test_eko_windows.py` |
| `yh proje kaydol <yol>` | `proje.py`, `cli.py` | `test_proje.py` |
| Grafik, `yh eko etki` | `eko/grafik.py` | `test_eko_grafik.py` |
| Görev dağıtımı, `yh eko gec` | `eko/koordinator.py` | `test_eko_koord.py` |
| Şirket haritası, `alt::` bağları | `eko/sirket.py` | `test_eko_sirket.py` |
| Harita kökü ≠ kod kökü | `ayar.py` (`kod_kok`), `git.py`, `kos.py` | `test_ayar.py`, `test_kod_kok_6b.py`, `test_iki_depo_commit_6c.py`, `test_uzak_harita.py` |
| yh-kur kayıt akışı | `skills/yh-kur/SKILL.md` | `test_kur.py`, `test_eklenti.py` |
| Kokpit panel kaydı, şema uyarısı | `harita/kokpit.js` (`panelKayit`, `ekoSemaUyari`) | `test_panel_kayit.py`, `test_eko_sema_uyari.py`, `test_kokpit_sekmeler.py` |

Kayıt verisi: `yol-haritasi/eko/projeler.toml`; `grafik.json` üretilir, elle düzenlenmez.

## 2. Sözleşmenin değişmezleri

- Şema sürümlüdür. Yeni alan yeni `bicim` ister; eski belge okunmaya devam eder (`sema.goc`), yeni alan kullanmayan
  belge taban biçimle yazılır. Sürüm değişirse kokpitteki `EKO_SEMA_BEKLENEN` ve `yh eko veri` çıktısına birlikte bak.
- Doğrulayıcı hata listesi verir, istisna atmaz. Bozuk kayıt yalnız kendini düşürür; bir türün hatası öteki türün
  kataloğuna sızmaz.
- Eko isteğe bağlıdır (K-0403): kayıt dizini yoksa hiçbir şey yazılmaz, motorun geri kalanı aynı çalışır.
- Makineye özel değer (SSH hedefi, kök yol, port) kayda girmez; kişinin `~/.yolharitasi/makineler.toml` dosyasında ya
  da `.yolharitasi.toml` içinde kalır.
- `etki`, `gec` ve şirket haritasının proje okumaları salt okunurdur. `kaydol` yalnız bu haritaya yazar, hedef
  projeye dokunmaz.
- Koordinatör `sira` ve `sahiplik` üstünde ince katmandır; kuralı orada yeniden yazma, çağır.
- Üst iş alt işe yalnız referansla bağlanır (`alt:: <proje>:<ID>`); başlık ya da durum kopyalanmaz.

## 3. Kök ayrımı

- `ayar.kok` haritanın, `ayar.kod_kok` kodun, doğrulamanın, git'in ve yazma sınırının köküdür. Yeni kodda hangisini
  kastettiğini seç; ikisinin ayrı olduğu durumu testte kur (`kod_dizini` dolu).

## 4. Yazmadan önce

- Maddede `not:: Eksik analizi` varsa onu oku: işin bir kısmı çoğu kez başka maddede yapılmıştır. Var olanı kanıt
  göstererek kapat, ikinci kopyasını kurma.
- Başka depoya yazan iş (`yh goster` çıktısında onay sorusu) kişi cevabı olmadan yürümez.
- Karar, not ve kayıt metnine gereksiz yere başka proje adı yazma: gizlilik bekçisi (`test_bekci.py`) listesi olan
  makinede düşer, listesi olmayan makinede geçer; hata dal birleşiminde görünür.

## 5. Kanıt ve kapanış

- Test paket olarak koşulur: `py -3.12 -m unittest tests.test_eko_katalog` (tablodaki ilgili dosyalar).
- `yh bitti <KOD> --kanit "test N/N tests/… · ruff/mypy temiz · dosya: <yol>"`. `dosya:` ile andığın her yol bu işte
  gerçekten değişmiş olmalı.
