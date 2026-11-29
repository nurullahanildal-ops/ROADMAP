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
- [x] **6** Araç envanteri: proje, kullanıcı ve eklenti skill / komut / kanca / MCP / eklenti listesi, salt okuma (yh arac) [id:: ekl-kur-6] ^ekl-kur-6
  - kaynak:: [[F-0020 Araç denetimi projede gereksiz skill kanca MCP eklentiyi ölç]]
  - efor:: sonnet-medium
  - [x] **6a** Ölçüm: son 30 gün oturum kaydından kanca başına bayt, MCP sunucusu başına çağrı, skill çağrısı; token tahmini (test) [id:: ekl-kur-6a] ^ekl-kur-6a
    - kaynak:: [[F-0020 Araç denetimi projede gereksiz skill kanca MCP eklentiyi ölç]]
    - efor:: sonnet-medium
    - kanit:: test 4/4 tests/test_olcum.py; ölçüm 471 oturum sayıldı; dosya: motor/yolharitasi/olcum.py
  - [x] **6b** Uygunluk: amaç kararı ve proje yapısıyla eşleştirme; kullanılmayan ve uzak = kapat adayı, belirsiz = koru (test) [id:: ekl-kur-6b] ^ekl-kur-6b
    - kaynak:: [[F-0020 Araç denetimi projede gereksiz skill kanca MCP eklentiyi ölç]]
    - efor:: sonnet-medium
    - kanit:: test 5/5 tests/test_uygunluk.py; ruff, mypy temiz; dosya: motor/yolharitasi/uygunluk.py, tests/test_uygunluk.py
  - [x] **6c** Ekleme önerisi: yh hat skill adayları ve yapıya uygun skill / MCP; ağ izinliyse arama; kurulum kişiye (test) [id:: ekl-kur-6c] ^ekl-kur-6c
    - kaynak:: [[F-0020 Araç denetimi projede gereksiz skill kanca MCP eklentiyi ölç]]
    - efor:: sonnet-medium
    - kanit:: test 7/7 tests/test_oneri.py; ruff, mypy temiz; dosya: motor/yolharitasi/oneri.py, tests/test_oneri.py
  - [x] **6d** Uygula: tek soru turu, onayla proje .claude/settings.json'a yazar, yedek ve geri alma; kullanıcı düzeyi yalnız öneri (test) [id:: ekl-kur-6d] ^ekl-kur-6d
    - kaynak:: [[F-0020 Araç denetimi projede gereksiz skill kanca MCP eklentiyi ölç]]
    - efor:: sonnet-medium
    - kanit:: test 854/854; dosya: motor/yolharitasi/arac_uygula.py, tests/test_arac_uygula.py
  - [x] **6e** Bağlantı: yarım zincirde sorgudan sonra, yeni projede skill aşaması araç aşamasına genişler, saglik hatırlatır (test) [id:: ekl-kur-6e] [dependsOn:: mot-bas-46] ^ekl-kur-6e
    - kaynak:: [[F-0020 Araç denetimi projede gereksiz skill kanca MCP eklentiyi ölç]]
    - efor:: sonnet-medium
    - kanit:: test 1275 çalıştı, 2 hata önceden var (test_kasa_temiz, K-0124 dosya adı Varez); dosya: motor/yolharitasi/hat.py, motor/yolharitasi/saglik.py, tests/test_arac_zincir.py
  - [x] **6f** Uçtan uca: örnek kasada sahte kayıtlarla ölçüm, öneri, yazım ve geri alma (test) [id:: ekl-kur-6f] ^ekl-kur-6f
    - kaynak:: [[F-0020 Araç denetimi projede gereksiz skill kanca MCP eklentiyi ölç]]
    - efor:: sonnet-medium
    - kanit:: test 1277 çalıştı, 2 hata önceden var (dosya adı K-0124 Varez); yeni test 2/2, ruff temiz; dosya: tests/test_arac_uctan_uca.py
