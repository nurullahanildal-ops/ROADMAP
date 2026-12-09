---
tur: fikir
id: F-0075
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
boyut: L
oncelik: hemen
merdiven: 2
dogrulandi: evet
maddeler: eko-ckr-1, eko-ckr-1a, eko-ckr-1b, eko-ckr-1c, eko-ckr-1d, eko-ckr-2, eko-ckr-2a, eko-ckr-2b, eko-ckr-3, eko-ckr-3a, eko-ckr-3b, eko-ckr-4, eko-ckr-4a, eko-ckr-4b, eko-ckr-4c, eko-ckr-4d, eko-ckr-5, eko-ckr-5a
ilerleme: 18/18
uygulandi: 2026-12-09
---
# F-0075 FAZ 3 Ortak sözleşmeler ve çekirdek: şema, katalog, grafik, koordinatör, kokpit iskeleti

## Amaç

FAZ 4-8'in dayanacağı şemalar, kayıtlar, grafik modeli, koordinatör ve kokpit modül iskeleti

## Kabul

- `yol-haritasi/eko/*.toml` şema doğrulayıcıdan geçer; kayıtlarda kişisel yol yok.
- `yh eko proje | makine | etki | gec` çalışır ve testleri var.
- Eklenti `src/` modüllerine bölünmüş; davranış aynı, mevcut eklenti testleri geçer; 12 sekme kabuğu görünür.
- Windows yol testleri (Türkçe harf, boşluk, uzun yol, junction / symlink, traversal) iki makinede geçer.

## Boyut gerekçesi

L: yeni `eko` paketi (şema, katalog, grafik, koordinatör), 1566 satırlık extension.js'in bölünmesi ve Windows yol testleri. İki makineye bölünür.

## İç tarama

- `[[motor]]` ve `proje.py` (F-0062): proje kaydı tabanı. MOT-DZN-2c (motor ekleme ön koşulu) EKO-CKR-1b'den önce biter.
- `~/.yolharitasi/makineler.toml` (§30): makine kaydı tabanı; makineye özel yollar orada kalır.
- `haritaveri.py`: kokpitin bugünkü JSON kaynağı.
- `ekip.py` ve `sahiplik.cakisma`: koordinatör bunların üstüne kurulur, yerine geçmez.
- Eklenti tek parça: `eklenti/yh-harita/extension.js` 1566, `harita/kokpit.js` 1382, `harita/harita.html` 908 satır; testler `tests/test_eklenti*.py`.

## Dış tarama

Merdiven 2. basamakta durdu: stdlib (`tomllib`, `dataclasses`, `json`) ve var olan kod yetiyor. Dış depo gerekmiyor.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer "katalog"`, `"şema"`, `"koordinatör"`, `"extension.js böl"`: aynı iş yok; F-0062 ve ekip kipi yeniden kullanılır.

## Seçilen yol

Stdlib şeması ve kayıtları (`yol-haritasi/eko/*.toml`, `bicim = 1`), `yh uret` ile üretilen `eko/grafik.json`, ekip kipinin üstünde ince koordinatör; eklenti build adımı olmadan modüllere bölünür.

## Neden hazırı değil

Şema kütüphaneleri (jsonschema, pydantic) paket kurulumu ister; depo kuralı yalnız stdlib. Grafik ve koordinatör yh'nin kendi madde / karar modeline bağlı; hazır parça yok.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-CKR

- 1 Katalog çekirdeği
  - 1a Sürümlü şema | sade: Proje, Makine, Ajan, Skill, MCP, Hook, Model, Sorun, Varlık; `bicim = 1`; doğrulayıcı; kişisel yol yok | dosyalar: motor/yolharitasi/eko/__init__.py, motor/yolharitasi/eko/sema.py, tests/test_eko_katalog.py
  - 1b Proje kaydı | sade: `[[motor]]` + envanter → `yol-haritasi/eko/projeler.toml`; `yh eko proje liste|goster|sec`; projede yalnız hafif bağlantı | sonra: 1a | dosyalar: motor/yolharitasi/eko/katalog.py, motor/yolharitasi/cli.py, tests/test_eko_katalog.py
  - 1c Makine kaydı | sade: makineler.toml + rol + donanım profili (verilen değer, sonra ölçülür) + kökler; `yh eko makine` | sonra: 1a | dosyalar: motor/yolharitasi/eko/katalog.py, tests/test_eko_katalog.py
  - 1d Modül yalıtımı | sade: bozuk kayıt ya da modül hatası tek modülde kalır, olay günlüğüne düşer | sonra: 1b | dosyalar: motor/yolharitasi/eko/katalog.py, tests/test_eko_katalog.py
- 2 Grafik veri modeli | sonra: 1
  - 2a Düğüm ve kenar | sade: düğüm türleri (ekosistem, proje, modül, dosya, ajan, skill, MCP, model, bilgisayar, görev, karar, sorun, sunucu, varlık) ve ilişkiler (bağımlıdır, üretir, tüketir, çağırır, test eder, sahiptir, yapılandırır, ortak kullanır, etkiler, çakışabilir); `eko/grafik.json` `yh uret` ile | dosyalar: motor/yolharitasi/eko/grafik.py, tests/test_eko_grafik.py
  - 2b Etki sorgusu | sade: `yh eko etki <düğüm>` geçişli etki; tek sorun kimliği, öteki projeye `yh fikir --motor` bağlı görev | sonra: 2a | dosyalar: motor/yolharitasi/eko/grafik.py, motor/yolharitasi/cli.py, tests/test_eko_grafik.py
- 3 Koordinatör sözleşmesi | sonra: 1
  - 3a Görev dağıtım kuralı | sade: makine uygunluğu + ortak dosya ön denetimi + bağımlılık; hazır iş yoksa öbür fazdan uygun iş; entegrasyon desktop | dosyalar: motor/yolharitasi/eko/koordinator.py, motor/yolharitasi/ekip.py, tests/test_eko_koord.py
  - 3b Proje geçiş kartı | sade: `yh eko gec <proje>`: son durum, açık işler, kararlar, bağlı dosyalar / projeler, son test (≤60 satır) | sonra: 3a | dosyalar: motor/yolharitasi/eko/koordinator.py, motor/yolharitasi/cli.py, tests/test_eko_koord.py
- 4 Kokpit modül iskeleti
  - 4a extension.js bölünür | sade: `src/` altında komut, veri, webview, ekip, proje modülleri; build adımı yok; mevcut eklenti testleri geçer | dosyalar: eklenti/yh-harita/extension.js, eklenti/yh-harita/src/, eklenti/yh-harita/package.json
  - 4b Panel kayıt defteri | sade: sabit panel kimliği + `panel.v1` şeması; sürümlü yerleşim göçü | sonra: 4a | dosyalar: eklenti/yh-harita/src/, harita/kokpit.js
  - 4c 12 sekme kabuğu | sade: Türkçe sekmeler; mevcut paneller yerlerine taşınır | sonra: 4b | dosyalar: harita/kokpit.js, harita/harita.html
  - 4d Veri sözleşmesi | sade: kokpit yalnız `yh … --json` okur; şema sürümü 1a ile aynı; fark varsa uyarır | sonra: 4c, 1a | dosyalar: eklenti/yh-harita/src/, harita/kokpit.js
- 5 Windows uyumluluk | sonra: 4
  - 5a Yol testleri | sade: Türkçe harf, boşluk, uzun yol, sürücü harfi, junction / symlink tespiti, path traversal reddi; iki makinede | dosyalar: tests/test_eko_windows.py

## Etki

FAZ 4–8'in hepsi bu fazın şemasını ve kayıtlarını kullanır. Dağılım: 1–3 masaüstü (`motor/yolharitasi/eko/*`), 4–5 laptop (`eklenti/`, `harita/`); ortak dosya `cli.py` için `sahiplik.cakisma` aynı anda vermez.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1a|EKO-CKR-1a]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1b|EKO-CKR-1b]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1c|EKO-CKR-1c]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1d|EKO-CKR-1d]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1|EKO-CKR-1]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-2a|EKO-CKR-2a]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-2b|EKO-CKR-2b]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-2|EKO-CKR-2]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-3a|EKO-CKR-3a]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-3b|EKO-CKR-3b]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-3|EKO-CKR-3]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-4a|EKO-CKR-4a]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-4b|EKO-CKR-4b]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-4c|EKO-CKR-4c]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-4d|EKO-CKR-4d]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-4|EKO-CKR-4]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-5a|EKO-CKR-5a]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-5|EKO-CKR-5]]
- Dersler: [[Projeler arası taşıma fikir bağlı maddede geri alınıyor]]
<!-- /yh:baglar -->
