---
tur: alan
kategori: "[[Pilot VAREZ]]"
kod: PIL-VZ
efor: opus-high
---
# VAREZ pilotu

Amaç: yh'yi VAREZ'e kurmak, bütün açık işleri sıraya koymak (§13, §17; Y5–Y7).

- [x] **1** Y5 VAREZ: ayar + init + içe aktarma [id:: pil-vz-1] [dependsOn:: ekl-kur-1a, ekl-kur-1b, ekl-kur-1c, ekl-kur-1d, ekl-kur-1e, ekl-kur-1f] ^pil-vz-1
  - kabul:: §16 Y5 kabul sütunu
  - [x] **1a** `.yolharitasi.toml` (kasa docs/, korunan yol kaynağı varez.selfdev.core:CORE_PATHS) + `yh init` [id:: pil-vz-1a] ^pil-vz-1a
    - kanit:: test 111/111; ölçüm: VAREZ init 25 dosya, dogrula 0 hata
  - [x] **1b** Obsidian'da `docs/` kasa olarak açılır [id:: pil-vz-1b] ^pil-vz-1b
    - kisi:: el
    - kanit:: kişi: VAREZ docs kasası Obsidian'da açıldı 2026-11-26 (obsidian.json)
  - [x] **1c** İçe aktarma 1: Node (Jarvis) ses yolu taşıma envanteri, R-108 açıkları, R-102 mikrofon [id:: pil-vz-1c] ^pil-vz-1c
    - kanit:: test 111/111; ölçüm: pilot SES-NODE 12, SES-R108 7, UI-R102P 13 madde; CORE onayı [?]
  - [x] **1d** İçe aktarma 2: docs/plans, PROGRESS, F0–F9, R-103, FINAL_ROADMAP (havuz), dev-inbox, operatör SORULAR [id:: pil-vz-1d] ^pil-vz-1d
    - kanit:: test 111/111; ölçüm: 313 birim içe aktarıldı (defter, plans, dev-inbox, SORULAR, F0–F9, R-103, FINAL_ROADMAP havuz)
  - [x] **1e** `yh kapsam` boş; kişi kararı gerekenler [?] [id:: pil-vz-1e] ^pil-vz-1e
    - kanit:: test 111/111; ölçüm: yh kapsam boş, 16 kişi kararı [?]
  - [x] **1f** İlk 30 maddenin sırası kişiyle [id:: pil-vz-1f] ^pil-vz-1f
    - kisi:: karar
    - kanit:: kişi: ilk 30 sıra kararı 2026-11-26 (VAREZ K-0001)
- [x] **2** Y6 CLAUDE.md ↔ skill uyarlaması + açılışın yeniden ölçülmesi [id:: pil-vz-2] [dependsOn:: pil-vz-1] ^pil-vz-2
  - kabul:: §17 ölçütleri
  - [x] **2a** CLAUDE.md `yh` bloğu + taşınan bölümlerin farkı [id:: pil-vz-2a] ^pil-vz-2a
    - kisi:: karar
    - kanit:: kişi: CLAUDE.md farkı onaylandı 2026-11-26 (VAREZ K-0002)
  - [x] **2b** Açılışta okunan bayt ölçümü (40 KB → ≤ 25 KB) [id:: pil-vz-2b] ^pil-vz-2b
    - kanit:: ölçüm: açılış 40,4 KB -> 23428 bayt
- [?] **3** Y7 İki hafta kullanım + §17 ölçümleri, `anlik "onay"` [id:: pil-vz-3] [dependsOn:: pil-vz-2] ^pil-vz-3
  - kisi:: el
  - soru:: PIL-VZ-3 kişi onayı bekliyor (kapı: kişi (el)); verilirse maddeye `onay:: kisi` yazılır
  - sorun:: S-0005
