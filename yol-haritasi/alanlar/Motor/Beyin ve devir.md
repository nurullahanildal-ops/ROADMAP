---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BEY
---
# Beyin ve devir

Amaç: sorgulama beyni, devir kartı, dosya yeri ve fikir hattı (§8–§10, §21; Y2).

- [x] **1** Y2 Beyin + devir + dosya + fikir hattı [id:: mot-bey-1] [dependsOn:: mot-cek-1] ^mot-bey-1
  - kabul:: §16 Y2 kabul sütunu
  - [x] **1a** `yh sor`: 13 niyet (nedir / nasil Y3, etki Y4) [id:: mot-bey-1a] ^mot-bey-1a
    - kabul:: her niyet için test
    - kanit:: test 81/81; test_beyin (13 niyet + serbest metin)
  - [x] **1b** Soru süzgeci + karar notları (otonom_kapsam / her_zaman_sor) [id:: mot-bey-1b] ^mot-bey-1b
    - kabul:: süzgeç kuralları test
    - kanit:: test 81/81; test_suzgec (CEVAP / OTONOM / SOR, cevap)
  - [x] **1c** Küçük / yapısal yeniden planlama (`planlar/<ID>-yeniden-<tarih>.md`, `yh uygula`) [id:: mot-bey-1c] ^mot-bey-1c
    - kanit:: test 81/81; test_suzgec.YenidenTesti
  - [x] **1d** `yh devir` kartı + karar kuralları (§9), `_durum/devir.md` [id:: mot-bey-1d] ^mot-bey-1d
    - kabul:: kart Y1'deki gerçek olaylardan üretilir; her kural test
    - kanit:: test 81/81; test_devir (kurallar + gerçek Y1 olayları)
  - [x] **1e** `yer` / `yayinla` + katalog (yerleşik) + VAREZ adaptörü arayüzü (§10) [id:: mot-bey-1e] ^mot-bey-1e
    - kanit:: test 81/81; test_fikir.DosyaTesti (yer / yayinla / katalog)
  - [x] **1f** `plan` / `karar` / `rapor` bilgi dosyaları [id:: mot-bey-1f] ^mot-bey-1f
    - kanit:: test 81/81; test_fikir.DosyaTesti.test_plan_rapor
  - [x] **1g** Fikir hattı (§21): kart, merdiven alanları, `dogrula` + GitHub doğrulaması, `yerlestir` [id:: mot-bey-1g] ^mot-bey-1g
    - kabul:: uydurma depo adı dogrula'da yakalanır
    - kanit:: test 81/81; test_fikir (aşamalar, uydurma depo, yerleştirme)
