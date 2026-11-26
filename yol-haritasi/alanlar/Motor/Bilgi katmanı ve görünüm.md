---
tur: alan
kategori: "[[Motor]]"
kod: MOT-GOR
efor: sonnet-medium
---
# Bilgi katmanı ve görünüm

Amaç: projeyi baştan sona görmek (§11, §23.1; Y3).

- [x] **1** Y3 Bilgi katmanı + görünüm [id:: mot-gor-1] [dependsOn:: mot-bey-1] ^mot-gor-1
  - kabul:: §16 Y3 kabul sütunu
  - [x] **1a** Katman: profil, belge dizini, sözlük, tarif, ders bağları, oturum maliyeti (karmayla yalnız değişen) [id:: mot-gor-1a] ^mot-gor-1a
    - kabul:: dizinler karmayla yalnız değişeni yeniler (test)
    - kanit:: test 94/94; test_cizim.KatmanTesti (karmayla yalnız değişen)
  - [x] **1b** `nedir` / `nasil` niyetleri [id:: mot-gor-1b] ^mot-gor-1b
    - kanit:: test 94/94; test_cizim.KatmanTesti.test_sozluk_nedir / test_tarif_nasil
  - [x] **1c** `Roadmap.md` içindekiler: çizili / -- / ★ / ▶ + pano (§11.1) [id:: mot-gor-1c] ^mot-gor-1c
    - kabul:: her durum için işaret testi
    - kanit:: test 94/94; test_cizim.RoadmapTesti (her işaret)
  - [x] **1d** `Bitiş.md` gantt + tahmin [id:: mot-gor-1d] ^mot-gor-1d
    - kanit:: test 94/94; test_cizim.DigerGorunumTesti.test_bitis_ve_tanitim
  - [x] **1e** `Harita.canvas` soy ağacı yerleşimi (§11.3) [id:: mot-gor-1e] ^mot-gor-1e
    - kabul:: üst kutu çocuklarının ortasında (test)
    - kanit:: test 94/94; test_cizim.CanvasTesti (üst kutu ortada)
  - [x] **1f** `00 Proje Tanıtımı.md` (≤ 3 KB) + grafik renkleri [id:: mot-gor-1f] ^mot-gor-1f
    - kanit:: test 94/94; test_cizim (tanıtım ≤ 3 KB)
  - [x] **1g** "Nerede kaldık?": Obsidian'ı açma (§11.2) [id:: mot-gor-1g] ^mot-gor-1g
    - kisi:: el
    - kabul:: örnek kasa Obsidian'da açılır (kişinin gözü)
    - kanit:: kişi: VAREZ docs kasası Obsidian'da açıldı 2026-11-26 (obsidian.json)
