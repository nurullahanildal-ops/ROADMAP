---
tur: alan
kategori: "[[Motor]]"
kod: MOT-HRT
---
# Harita (4. parça)

- [x] **12** Durumlar yazıyla: süzgeç, renk anahtarı ve ayrıntıda sembol yerine Tamamlanan, Devam eden, Yarım kalan, Sırada [id:: mot-hrt-12] ^mot-hrt-12
  - kabul:: kokpit.js tek durum adı tablosu: x Tamamlanan · / Devam eden · / (kos ya da açık oturum üzerinde değil) Yarım kalan · boş Sırada · ? Soru bekleyen · ! Engelli · - İptal edilen; 'Tüm durumlar' seçicisi, renk anahtarı, ayrıntı çekmecesi ve metro çekmecesi bu adı yazar (çıplak '☑ x' kalmaz, sembol adın yanında durabilir); MIKON metinleri aynı tablodan; yarım ayrımı haritaveri'den ([/] madde kos canlı maddesi değilse yarim: true); süzgeçte Yarım kalan ayrı seçenek; test: seçici metinleri, renk anahtarı, yarım ayrımı
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P0
  - dosyalar:: harita/kokpit.js, motor/yolharitasi/haritaveri.py, tests/test_harita_suzgec.py, tests/test_haritaveri.py
  - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni]]
  - sade:: Haritada işin durumu işaretle değil kelimeyle yazar: tamamlanan, devam eden, yarım kalan
  - bulundu:: mot-hrt-5c
  - kanit:: test 622/622; ruff ve mypy temiz; dosya: harita/kokpit.js
