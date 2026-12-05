---
tur: fikir
id: F-0072
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
boyut: M
oncelik: hemen
merdiven: 2
dogrulandi: evet
maddeler: eko-ksf-1, eko-ksf-1a, eko-ksf-1b, eko-ksf-2, eko-ksf-2a, eko-ksf-2b, eko-ksf-3, eko-ksf-3a, eko-ksf-4, eko-ksf-4a
ilerleme: 10/10
uygulandi: 2026-12-06
---
# F-0072 FAZ 0 Keşif ve ana plan: C diski metadata envanteri, proje kaydı, plan eşleme

## Amaç

C diski ve projeler yalnız metadata ile envanterlenir; projeler yh'ye motor olarak bağlanır; mevcut proje planları ekosistemle eşlenir (masaüstü, salt okunur)

## Kabul

- `yh eko envanter` içerik okumadan rapor verir; süre, dizin sayısı ve okunan bayt ölçülür (okunan içerik baytı 0).
- Sahibi ya da amacı belli olmayan proje `belirsiz` işaretli; yinelenen adaylar listede.
- Kişinin onayladığı projeler `[[motor]]` olarak kayıtlı; `yh proje liste` onları gösterir.
- Her kayıtlı motorun haritası okunmuş; yarım işler, birbirini engelleyenler, yinelenen araç / model TASARIM §32 proje tablosunda.

## Boyut gerekçesi

M: tek yeni modül (envanter.py) + CLI + test; kalan iş komut çalıştırma, kişi onayı ve rapor. Taşıma yok, servis yok.

## İç tarama

- `yh proje tara` / `yh proje ekle` ve `[[motor]]` (F-0062, MOT-PRJ, 16/16 bitti): proje kaydı hazır, yeniden kullanılır.
- `yh katman` (proje / modül katmanı) ve `olcum.py`: ölçüm deseni hazır.
- MOT-DZN (F-0063) `yh tasi`: harita içi düzen; disk taşıma yapmaz.
- VAREZ R-104: `C:\VAREZ\99-sistem\katalog.db` `dosya` ve `tasima` tabloları; envanter çıktısı bu biçimle uyumlu tutulur.
- Eksik olan: disk düzeyinde, içerik okumayan, git kökü bilen envanter. Projede yok.

## Dış tarama

Merdiven 2. basamakta durdu: ihtiyaç iç kod (`os.scandir`, `git` alt süreç) ve kurulu platformla karşılanıyor; dış depo gerekmiyor.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer "envanter"`, `"C diski"`, `"proje kaydı"`: aynı iş yok; F-0062 proje kaydı yeniden kullanılır.

## Seçilen yol

Stdlib metadata tarayıcısı (scandir + git alt süreç) ve var olan `yh proje ekle` akışı. İçerik okunmaz, dosya taşınmaz.

## Neden hazırı değil

Disk araçları (WizTree, du) git kökü, remote, dal ve proje sınıfı vermez, içerik okumama sözü de vermez. Gereken küçük bir stdlib parçası.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-KSF

- 1 Envanter komutu | dosyalar: motor/yolharitasi/envanter.py, motor/yolharitasi/cli.py, tests/test_envanter.py
  - 1a Metadata tarayıcı | sade: izinli kökler `[eko] kokler`; dışlama: Windows, Program Files, AppData, node_modules, .venv, cache, build, .git içi, oyun klasörleri; scandir metadata + git kökü, remote, dal, son commit; büyük dosya ve CAD/STL/OBJ/PLY/model sayımı; içerik okunmaz
  - 1b Çıktı ve ölçüm | sade: `_durum/eko/envanter.json` + md özet; süre, dizin sayısı, okunan bayt | sonra: 1a
- 2 Masaüstü gerçek envanteri | sonra: 1 | dosyalar: yol-haritasi/rapor/
  - 2a Tarama ve rapor | sade: C:\Projeler, C:\VAREZ, Documents\3D-PROJELER, C:\AI, C:\projects, C:\reference(s), C:\yhw; yinelenen adaylar (VarezIntercomApp / VarezEternalcom, reference / references, RoadMapSkill / yh-ornek)
  - 2b Sınıflandırma ve hedef önerisi | sade: proje başına amaç, yığın, bağlı projeler, önerilen kanonik yer (C:\VAREZ-SIRKET\…), risk; taşıma yok | sonra: 2a
- 3 Projeleri bağla | sonra: 2 | dosyalar: .yolharitasi.toml
  - 3a Motor kaydı | sade: önerilenler kişi onayıyla `yh proje ekle`; Varez Şirket önce; başka depoya yazılmaz (K-0280)
- 4 Mevcut planların eşlenmesi | sonra: 3 | dosyalar: docs/TASARIM.md, yol-haritasi/rapor/
  - 4a Proje planları karşılaştırması | sade: her motorun haritası okunur: yarım projeler, birbirini engelleyenler, yinelenen özellik / araç / model; TASARIM §32 proje tablosu güncellenir

## Etki

FAZ 1–9'un girdisi: proje listesi (FAZ 3 kataloğu), taşıma adayları (FAZ 6), model klasörleri (FAZ 8). Masaüstünde salt okunur; laptop gerekmez.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 0 Keşif ve ana plan — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-1a|EKO-KSF-1a]], [[FAZ 0 Keşif ve ana plan — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-1b|EKO-KSF-1b]], [[FAZ 0 Keşif ve ana plan — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-1|EKO-KSF-1]], [[FAZ 0 Keşif ve ana plan — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-2a|EKO-KSF-2a]], [[FAZ 0 Keşif ve ana plan — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-2b|EKO-KSF-2b]], [[FAZ 0 Keşif ve ana plan — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-2|EKO-KSF-2]], [[FAZ 0 Keşif ve ana plan — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-3a|EKO-KSF-3a]], [[FAZ 0 Keşif ve ana plan — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-3|EKO-KSF-3]], [[FAZ 0 Keşif ve ana plan — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-4a|EKO-KSF-4a]], [[FAZ 0 Keşif ve ana plan — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-4|EKO-KSF-4]]
<!-- /yh:baglar -->
