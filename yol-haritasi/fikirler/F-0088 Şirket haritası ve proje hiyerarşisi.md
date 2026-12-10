---
tur: fikir
id: F-0088
durum: yerlesti
kaynak: kisi
tarih: 2026-12-09
merdiven: 2
boyut: L
dogrulandi: hayir
maddeler: eko-ckr-10, eko-ckr-10a, eko-ckr-10b, eko-ckr-11, eko-ckr-11a, eko-ckr-11b, eko-ckr-12, eko-ckr-12a, eko-ckr-12b
ilerleme: 9/9
uygulandi: 2026-12-10
---
# F-0088 Şirket haritası ve proje hiyerarşisi

## Amaç

YH şirketin yönetim beyni olur: şirket haritası proje haritalarını bağlar ve özetler, kopyalamaz. Proje / alt proje / modül ayrımı ölçütle yapılır, hiyerarşi derinliği sınırsızdır ve grafikten gelir; depolar iç içe konmaz. Uzmanlık motorlarının görünen adları (Varez Göz, Devre, Biçim, Kurgu, Ses, Ufuk, Terzi) kayda girer.

## Kabul

- Proje kaydı `bicim = 2`: `ust`, `tur` (sirket, motor, urun, musteri, arac, deney), `gorunen`, `modul` tablosu (göreli yol); `bicim = 1` kayıtları göçle okunur.
- Döngülü `ust` zinciri doğrulayıcıda hata verir.
- Beş soruluk sınıflama (ayrı harita, ayrı git, bağımsız kullanım, kendi testi, ayrı sahiplik; 3+ evet = proje) `yh eko proje sinifla <yol>` ile öneri verir.
- `projeler/sirket/` şirket haritası açılır; üst iş `alt:: <proje>:<ID>` ile alt işlere bağlanır, ilerlemesi alt haritalardan hesaplanır (kopya yok).
- Motorlar görünen adlarıyla kayıtta; başka depoya yazım yalnız kişi onayıyla (K-0283).

## Boyut gerekçesi

L: şema sürümü + göç, sınıflama, şirket haritası + rollup, motor kayıtları; dört dal.

## İç tarama

- `eko/sema.py` 9 tür, `bicim = 1`, kişisel yol yasak; `eko/katalog.py` makine kaydı var, proje kaydı EKO-CKR-1b-x ile geliyor.
- `proje.py` `[[motor]]` tablosu ve `coz`; kayıtlı motor yalnız Doublepc.
- K-0362 proje haritaları ROADMAP `projeler/<ad>/`; F-0082 / F-0083 eski haritaları taşır.
- Hiyerarşi (üst / alt proje, modül) hiçbir fazda planlanmamış; TASARIM §32'de yalnız "modül" düğümü ve "sahiptir" kenarı var.
- F-0085 (çok projeli çalışma alanı) bu fikre birleşir.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| backstage/backstage | — | 2026 | Apache-2.0 | TypeScript | 2 | ilham | yalnız ilişki modeli: partOf/hasPart, ownedBy, dependsOn, lifecycle; liste kaynağı: serbest |

## Sorgular

- `yh sor benzer "proje hiyerarşisi"`: EKO-CKR-1b, EKO-CKR-2a.
- `yh sor benzer "şirket haritası"`: K-0362, F-0082.

## Seçilen yol

Backstage'in ilişki modeli toml kayda uyarlanır (kod alınmaz); hiyerarşi kayıtta `ust` alanıyla, rollup okuma anında hesaplanır.

## Neden hazırı değil

Backstage bir web platformu (Node, veritabanı); yalnız stdlib kuralı ve markdown harita modeliyle uyuşmaz.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-CKR

- 10 Proje hiyerarşisi
  - 10a Şema bicim 2 | sade: proje kaydına üst proje, tür, görünen ad ve modül eklenir; eski kayıt göçle okunur | dosyalar: motor/yolharitasi/eko/sema.py, tests/test_eko_sema.py
  - 10b Sınıflama ölçütü | sade: beş soruyla bir klasörün proje mi modül mü olduğu önerilir | dosyalar: motor/yolharitasi/eko/katalog.py, tests/test_eko_katalog.py
- 11 Şirket haritası
  - 11a Şirket haritası iskeleti | sade: şirket haritası açılır; üst iş alt işlere proje ve kimlikle bağlanır | dosyalar: motor/yolharitasi/eko/sirket.py, tests/test_eko_sirket.py
  - 11b İlerleme toplama | sade: üst işin ilerlemesi alt haritalardan hesaplanır, kopyalanmaz | dosyalar: motor/yolharitasi/eko/sirket.py, tests/test_eko_sirket.py
- 12 Motor kaydı
  - 12a Görünen adlar | sade: motorlar Varez'deki işlevine göre adlarıyla kayda girer; klasör adı taşımada değişir | dosyalar: yol-haritasi/eko/
  - 12b Motor projeleri kaydı | sade: Varez ve motor depoları kayda alınır; başka depoya yazım kişi onayıyla | dosyalar: yol-haritasi/eko/

## Etki

Fikir C (yetenek), D (Varez köprüsü) ve FAZ 6 taşımaları bu kayda dayanır. Bağ: 10a ← EKO-CKR-1b-3; 2a ← 10a.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-10a|EKO-CKR-10a]], [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-10b|EKO-CKR-10b]], [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-10|EKO-CKR-10]], [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-11a|EKO-CKR-11a]], [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-11b|EKO-CKR-11b]], [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-11|EKO-CKR-11]], [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-12|EKO-CKR-12]], [[FAZ 3 Ortak sözleşmeler ve çekirdek 3 — harita kökü kod kökünden ayrılır#^eko-ckr-12a|EKO-CKR-12a]], [[FAZ 3 Ortak sözleşmeler ve çekirdek 3 — harita kökü kod kökünden ayrılır#^eko-ckr-12b|EKO-CKR-12b]]
<!-- /yh:baglar -->
