---
tur: fikir
id: F-0086
durum: reddedildi
kaynak: kisi
tarih: 2026-12-09
boyut: M
karar: K-0673
---
# F-0086 Proje yönlendirici: cümleden doğru projeye, o projenin kuralları ve skill'leriyle

## Amaç

Kayıtta proje başına konu anahtarları, kurallar ve skill listesi; yh eko proje sec "<cümle>" --json sıfır token eşleşmeyle aday projeyi döner ('arduino robot kolu' → Varez Robotics); Varez adaptörü Claude'u o proje kökünde açar, bağlı projeler --add-dir.

## Kabul

- Kayıtta proje başına `konu`, `kurallar`, `skills` alanları.
- `yh eko proje sec "arduino ile robot kolu yap" --json` ilk adayı Varez Robotics verir; eşleşme sıfır token, Türkçe harf katlamalı; aday yoksa yeni proje yeri önerisi.
- Varez adaptörü için motor fikri: Claude o proje kökünde açılır, bağlı projeler `--add-dir`.

## Boyut gerekçesi

M: kayıt alanları + eşleştirici + CLI ucu + Varez tarafına motor fikri.

## İç tarama

- EKO-VRZ-5a Jarvis köprüsü `yh eko proje liste|sec` uçlarını sabitlemeyi planlıyor; bu kart `sec`'i cümle ile çalışır kılar.
- Varez: `varez/claude/adapter.py` `run(prompt, workdir)` Claude'u `cwd=workdir` başlatıyor; `varez/claudevoice/router.py` kelime kökü sezgisiyle model seçiyor (aynı yöntem).
- Varez Robotics: kökte CLAUDE.md, 14 skill (arduino-programming, motor-control…), fiziksel işlem onay kancası; doğru kökte açılınca kendiliğinden yüklenir.

## Dış tarama

Merdiven 1. basamakta durdu: Varez'in kendi router.py yöntemi (sıfır token kelime kökü) yetiyor.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer "Jarvis"`: EKO-VRZ-5, 5a.

## Seçilen yol

Kayıtta konu anahtarı + Türkçe katlamalı eşleştirme; Varez tarafı motor fikri (onaylı).

## Neden hazırı değil

Eşleştirme kayda bağlı; hazır parça yok, Varez'in yöntemi örnek alınır.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-VRZ

- 7 Proje yönlendirici
  - 7a Kayıt alanları | sade: `konu = [...]`, `kurallar` (CLAUDE.md yolu), `skills` (proje .claude/skills listesi otomatik) | dosyalar: motor/yolharitasi/eko/katalog.py, tests/test_eko_katalog.py
  - 7b Cümleden proje | sade: `yh eko proje sec "<cümle>" --json`; Türkçe katlamalı sıfır token eşleşme, güvene göre sıralı aday; yoksa yeni proje yeri | sonra: 7a | dosyalar: motor/yolharitasi/eko/katalog.py, motor/yolharitasi/cli.py, tests/test_eko_katalog.py
  - 7c Varez adaptörü motor fikri | sade: adapter.run workdir = sec kökü, bağlı projeler --add-dir; Varez deposuna yazma kişi onayıyla | sonra: 7b | dosyalar: yol-haritasi/rapor/

## Etki

Varez 'arduino projesi yap' cümlesinde Varez Robotics kökünde, oranın kuralları ve skill'leriyle çalışır. Bağ: 7a ← EKO-CKR-1b; 7c ↔ EKO-VRZ-1a, 5a.
