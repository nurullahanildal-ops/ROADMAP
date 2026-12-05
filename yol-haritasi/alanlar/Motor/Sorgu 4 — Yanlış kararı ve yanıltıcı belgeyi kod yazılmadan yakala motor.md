---
tur: alan
kategori: "[[Motor]]"
kod: MOT-SRG
---
# Sorgu (4. parça)

- [x] **20** Teşhis bulgusu sorgula kaydına girsin: teshis merceği süzgeçte, kanıt olaylar.jsonl satırı; teşhis özeti satır numarası versin, test_yh_soru_uctan_uca expectedFailure kalksın [id:: mot-srg-20] [dependsOn:: mot-srg-21] ^mot-srg-20
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/sorgu_paket.py,motor/yolharitasi/teshis.py,commands/yh-soru.md,tests/test_yh_soru_uctan_uca.py
  - sade:: /yh-soru'nun bulduğu kök neden kayda düşmeden girer.
  - kuyruk:: sonra
  - bulundu:: mot-srg-16a
  - oncelik:: P3
  - soru:: yh teshis çıktısında satır numarası görünmesi için cli.py'de tek satır değişmeli (olay.oku yerine teshis.oku). cli.py madde dosyalarında yok; yazayım mı?
  - secenek:: cli.py'yi değiştir
  - secenek:: Ayrı madde aç
  - oneri:: cli.py'yi değiştir
  - karar:: K-0251
  - sorun:: S-0070
  - kanit:: 7 test dosyası 52 test OK, test_yh_soru_uctan_uca'da expectedFailure yok; cli.py:922 teshis.oku (K-0251) MOT-SRG-21 commit d9e8bff7 ile girmiş; ruff/mypy temiz
- [x] **17a** Ana oturumda taslağı .claude/skills/mot-srg/SKILL.md'ye kopyala (K-0248; işçiye korunan yol; taslak: C:/Users/USER/AppData/Local/Temp/claude/6d682fdf6c42ab59/7b43b7b3-2304-4085-abf3-bd91ad5bf05e/scratchpad/skills/mot-srg/SKILL.md) [id:: mot-srg-17a] ^mot-srg-17a
  - ust:: mot-srg-17
  - efor:: sonnet-medium
  - dosyalar:: .claude/skills/mot-srg/SKILL.md
  - sade:: Hazır sorgu işi rehberi taslağını geçici klasörden kalıcı yerine taşı
  - bulundu:: mot-srg-17
  - soru:: MOT-SRG-17a Hazır sorgu işi rehberi taslağını geçici klasörden kalıcı yerine taşı: bu iş korunan dosyaya dokunuyor (.claude/skills/mot-srg/SKILL.md). Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır); onaylıyor musun?
  - sorun:: S-0068
  - secenek:: Evet, yap: Hazır sorgu işi rehberi taslağını geçici klasörden kalıcı y…
  - secenek:: Bekle: .claude/skills/mot-srg/SKILL.md için önce planı göster
  - secenek:: Hayır: Hazır sorgu işi rehberi taslağını geçici klasörde… yapılmasın
  - oneri:: Evet, yap: Hazır sorgu işi rehberi taslağını geçici klasörden kalıcı y…
  - karar:: K-0250
  - onay:: kişi 2026-12-03: Evet, yap: Hazır sorgu işi rehberi taslağını geçici klasörden kalıcı y… (panelden, 2026-12-03) (K-0250)
  - oncelik:: P3
  - kanit:: dosya: .claude/skills/mot-srg/SKILL.md taslaktan kopyalandı, cmp aynı, CR 0 · kişi onayı K-0250 · test 194/194 OK (paket listesi 20 dosya) · commit yok, sürücüye
- [x] **22** /yh-soru talimatı motorla uyuşmuyor: süzgeç düğümsüz teşhis sorusunu reddediyor, bulgu 'baslik' değil 'ozet' istiyor [id:: mot-srg-22] ^mot-srg-22
  - kabul:: yh sor --kisiye … --konu teshis düğümsüz SOR/CEVAP döner (suzgec.py:279-285); /yh-soru komut metni bulgu alanını 'ozet' yazar ya da motor 'baslik'ı da kabul eder; test
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/suzgec.py, motor/yolharitasi/sorgu_paket.py
  - sade:: Teşhis talimatındaki iki komut olduğu gibi koşulunca hata veriyor ya da bulguyu düşürüyor.
  - oncelik:: P3
  - kanit:: test 549/549 tests/ (paket listesi + suzgec, yh_soru; satır kısaltma sonrası 31/31) · dosya: motor/yolharitasi/suzgec.py, commands/yh-soru.md, tests/test_suzgec.py · ruff temiz · mypy koşulamadı: Uygulama Denetimi engeli (os error 4551)
