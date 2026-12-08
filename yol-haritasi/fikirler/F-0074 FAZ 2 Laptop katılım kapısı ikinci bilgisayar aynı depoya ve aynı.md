---
tur: fikir
id: F-0074
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
boyut: M
oncelik: hemen
merdiven: 1
dogrulandi: evet
maddeler: eko-ktl-1, eko-ktl-1a, eko-ktl-1b, eko-ktl-2, eko-ktl-2a, eko-ktl-2b, eko-ktl-3, eko-ktl-3a, eko-ktl-3b, eko-ktl-3c, eko-ktl-4, eko-ktl-4a
ilerleme: 12/12
uygulandi: 2026-12-08
---
# F-0074 FAZ 2 Laptop katılım kapısı: ikinci bilgisayar aynı depoya ve aynı görev ağacına bağlanır

## Amaç

Laptop aynı ortak depoya ve aynı görev ağacına bağlanır, ilk bağımsız işini yapar; kapı testleri geçmeden paralel geliştirme başlamaz

## Kabul

Gerçek iki makinede 9 kapı maddesi geçer ve `yh eko kapi laptop` raporu kanıt olarak kaydedilir:
1. Laptop Gitea'ya SSH anahtarıyla erişir.
2. Laptop ortak depoyu klonlar (ya da mevcut klonun uzağı Gitea'ya çevrilir).
3. Masaüstü push eder, laptop pull ile aynı SHA'yı alır.
4. Laptop push eder, masaüstü aynı SHA'yı alır.
5. Görev ağacı özeti (`yh sira` / `yh sor durum`) iki makinede aynı.
6. Aynı madde iki makineye aynı anda verilmez (atomik sahiplik).
7. Farklı maddeler iki makinede paralel yürür.
8. Çakışmalı merge ana ağacı bozmaz.
9. Laptopun ilk bağımsız görevi dalda commit, push ve PR ile birleşir.

## Boyut gerekçesi

M: tek yeni modül (`eko/kapi.py`) + test; kalanı var olan ekip kipi ve kurulum akışının gerçek iki makinede yürütülmesi.

## İç tarama

- Ekip kipi F-0067: `yh ekip kip uye`, `yh ekip al / sina / birlestir`, `refs/yh/*`, `sahiplik.cakisma`. MOT-EKP-6b (gerçek laptop denemesi) bu kapının kanıtıyla kapanır.
- §30 uzak makine: `makineler.toml` laptop 10.77.0.2, SSH çalışıyor; `yh uzak` ile salt okunur denetim yapılabilir.
- `kur_kullanici.py --eksikleri-kur` ve F-0073 7a / 7b katılım paketi.
- `[kos] makineler = ["laptop"]` ayarı zaten açık.

## Dış tarama

Merdiven 1. basamakta durdu: iş projede var (ekip kipi, uzak makine, kurulum). Dış depo gerekmiyor.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer "laptop"`, `"ikinci makine"`, `"ekip"`: MOT-EKP-5 / 6 bulundu; kopya açılmaz, MOT-EKP-6b bu kapıya bağlanır.

## Seçilen yol

Var olan ekip kipi ve kurulum akışı gerçek iki makinede yürütülür; yeni parça yalnız tek rapor komutu `yh eko kapi laptop`.

## Neden hazırı değil

Ekip kipi hazır; eksik olan dokuz koşulu tek raporda toplayan kanıt komutu. Küçük ve projeye özgü.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-KTL

- 1 Laptop hazırlığı
  - 1a Salt okunur denetim | sade: SSH ya da `yh uzak` ile Windows 11, PowerShell, Git, OpenSSH, Python (`py -0`), Claude Code, VS Code + yh eklentisi, disk / RAM / GPU; kurulum yok | dosyalar: yol-haritasi/rapor/
  - 1b Devir kartı üret | sade: EKO-GIT-7b şablonuyla gerçek değerler; kartın en üstünde kesin başlık "LAPTOP KATILIMI HAZIR — İKİNCİ WINDOWS 11 BİLGİSAYARDA `/yh-kos` BAŞLAT." | sonra: 1a | dosyalar: yol-haritasi/rapor/, README.md
- 2 Laptop katılımı | sonra: 1
  - 2a Kurulum ve klon | sade: kişi laptopta kartı izler: eksikler onayla kurulur, anahtar Gitea'ya eklenir, klon (ya da uzak Gitea'ya çevrilir), `yh.makine laptop`, `yh ekip kip uye`
  - 2b İlk bağımsız görev | sade: laptopta `/yh-kos`, 3a sahiplenilir, dalda commit, push, PR | sonra: 2a
- 3 Kesin kabul kapısı | sonra: 2
  - 3a İki yönlü Git | sade: desktop push → laptop pull; laptop push → desktop alır; `origin/main` SHA ve görev ağacı özeti iki makinede eşit | dosyalar: motor/yolharitasi/eko/kapi.py, tests/test_eko_kapi.py
  - 3b Sahiplik yarışı ve merge | sade: aynı madde iki makineye verilmez; farklı maddeler paralel; çakışmalı merge ana ağacı bozmaz | sonra: 3a | dosyalar: motor/yolharitasi/eko/kapi.py, tests/test_eko_kapi.py
  - 3c `yh eko kapi laptop` | sade: tek rapor geçti / kaldı; kanıt dosyası; MOT-EKP-6b bu kanıtla kapanır | sonra: 3b | dosyalar: motor/yolharitasi/eko/kapi.py, motor/yolharitasi/cli.py, tests/test_eko_kapi.py
- 4 Paralel başlangıç | sonra: 3
  - 4a Paralel devir kartı | sade: iki makinenin FAZ 3 iş listesi ve dosya sahipliği; laptop `/yh-kos` sürer | dosyalar: yol-haritasi/rapor/

## Etki

Laptopta `/yh-kos` EKO-KTL-1b kartıyla başlar. Paralel geliştirme ancak EKO-KTL-3c geçip FAZ 2 kilometresi kapanınca açılır (faz kapısı). MOT-EKP-6b bu kanıtla kapanır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-1a|EKO-KTL-1a]], [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-1b|EKO-KTL-1b]], [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-1|EKO-KTL-1]], [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-2a|EKO-KTL-2a]], [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-2b|EKO-KTL-2b]], [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-2|EKO-KTL-2]], [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-3a|EKO-KTL-3a]], [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-3b|EKO-KTL-3b]], [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-3c|EKO-KTL-3c]], [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-3|EKO-KTL-3]], [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-4a|EKO-KTL-4a]], [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-4|EKO-KTL-4]]
<!-- /yh:baglar -->
