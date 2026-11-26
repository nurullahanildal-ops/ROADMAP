---
tur: alan
kategori: "[[Eklenti]]"
kod: EKL-KUR
efor: opus-high
---
# Eklenti ve kurulum

Amaç: Claude Code eklentisi, /yh, kancalar, projeme kur (§12, §22; Y4).

- [ ] **1** Y4 Eklenti + /yh + yh-kur + keşif [id:: ekl-kur-1] [dependsOn:: mot-gor-1a, mot-gor-1b, mot-gor-1c, mot-gor-1d, mot-gor-1e, mot-gor-1f] ^ekl-kur-1
  - kabul:: §16 Y4 kabul sütunu
  - [x] **1a** skills/yh/SKILL.md + reference/ (bicim, siralama, beyin, devir, dosya, fikir) [id:: ekl-kur-1a] ^ekl-kur-1a
    - kanit:: test 107/107; test_eklenti.EklentiDosyalariTesti (SKILL ≤ 6 KB, 6 reference, 16 niyet)
  - [x] **1b** commands/yh.md (+ /yh-agir denemesi: model ön bilgisi) [id:: ekl-kur-1b] ^ekl-kur-1b
    - kanit:: test 107/107; test_eklenti.test_skill_ve_komutlar (/yh, /yh-agir model: opus)
  - [x] **1c** Kancalar: SessionStart 3 satır imleç; Stop kapatılmamış iş + bağlam tahmini [id:: ekl-kur-1c] ^ekl-kur-1c
    - kanit:: test 107/107; test_eklenti.KancaTesti (SessionStart ≤ 3 satır, Stop bağlam %)
  - [x] **1d** `yh saglik` (§14) + `yh uyarla` [id:: ekl-kur-1d] ^ekl-kur-1d
    - kanit:: test 107/107; test_eklenti.SaglikTesti (saglik + uyarla CLAUDE.md'ye dokunmaz)
  - [x] **1e** skills/yh-kur + `yh kur --kesif` (salt okuma, önbellek kullanıcı klasöründe) [id:: ekl-kur-1e] ^ekl-kur-1e
    - kabul:: keşif VAREZ'de projeye hiçbir dosya yazmadı
    - kanit:: test 107/107; test_eklenti.KesifTesti; ölçüm: VAREZ keşfi 3,6 sn, git status aynı, özet 2793 bayt
  - [x] **1f** Keşif katmanı: kod haritası (graphify / stdlib), sıcak noktalar, taban, `etki` niyeti [id:: ekl-kur-1f] ^ekl-kur-1f
    - kanit:: test 107/107; test_eklenti (kod haritası karmalı, etki, taban --onay)
  - [ ] **1g** .claude-plugin/plugin.json + kişinin kurulumu (`/plugin marketplace add`, `/plugin install`) [id:: ekl-kur-1g] ^ekl-kur-1g
    - kisi:: el
  - [ ] **1h** İki gerçek oturum `/yh` ile madde kapattı [id:: ekl-kur-1h] ^ekl-kur-1h
    - kisi:: el
- [ ] **2** Y8 Kademe 2–3 sürücüler (VS Code döngüsü, gece operatörü) + VAREZ DEV → fikir hattı [id:: ekl-kur-2] [dependsOn:: ekl-kur-1] ^ekl-kur-2
  - kisi:: karar
  - kabul:: ayrı onay
