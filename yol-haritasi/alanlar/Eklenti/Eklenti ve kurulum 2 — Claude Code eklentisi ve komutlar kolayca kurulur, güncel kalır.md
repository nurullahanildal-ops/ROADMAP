---
tur: alan
kategori: "[[Eklenti]]"
kod: EKL-KUR
efor: opus-high
---
# Eklenti ve kurulum (2. parça)

Amaç: Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır.

- [x] **5** Kurulum güncel tutar: depoda olmayan komut ve skill kaldırılır, eski sürüm sorularak güncellenir [id:: ekl-kur-5] ^ekl-kur-5
  - kabul:: kur_kullanici: ~/.claude/commands altındaki depoda olmayan yh*.md ve ~/.claude/skills/yh, yh-kur altındaki depoda olmayan dosyalar listelenir, sor onayıyla kaldırılır; depodakinden farklı (eski) komut ve skill dosyaları sor onayıyla güncellenir (bugün yalnız uyarı, skill'de uyarı bile yok); yh saglik kurulu kopya eski ya da eksikse tek satır uyarı verir; test: eksik, eski, fazla üç durum
  - boyut:: S
  - efor:: sonnet-medium
  - oncelik:: P1
  - dosyalar:: kur_kullanici.py, tests/test_eklenti.py, motor/yolharitasi/saglik.py
  - kaynak:: [[K-0085 Eksik yh komutları kurulsun, yh-agir silinsin]]
  - sade:: Kurulumdan sonra silinen komut menüde kalmaz, yeni komut hemen görünür
  - kanit:: test 627/627; dosya: kur_kullanici.py
