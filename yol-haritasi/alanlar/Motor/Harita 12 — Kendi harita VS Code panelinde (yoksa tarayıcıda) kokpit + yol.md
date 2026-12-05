---
tur: alan
kategori: "[[Motor]]"
kod: MOT-HRT
---
# Harita (12. parça)

- [x] **49b** Kenar kokpit ve bant çizimi [id:: mot-hrt-49b] [dependsOn:: mot-hrt-49a] ^mot-hrt-49b
  - ust:: mot-hrt-49
  - kaynak:: [[F-0064 Canlı koşu paneli her ajanın işi, modeli, aşaması ve zaman çizelgesi]]
  - efor:: sonnet-medium
  - oncelik:: P3
  - dosyalar:: eklenti/yh-harita/extension.js, harita/kokpit.js, tests/test_eklenti_canli_yuva.py
  - kanit:: kokpit.js canliBantHtml + extension.js kenarCanli: ajan başına blok, ajan sayısı, sürücü aşaması, takılma uyarısı (çizim anında da hesaplanır, kenar 30 sn nabız). 391 test OK (3 atlandı), yeni 3 çizim testi dahil; ruff temiz; mypy motor temiz (154 dosya). Panelde gözle deneme yapılmadı (50b).
- [ ] **50** Koşu zaman çizelgesi [id:: mot-hrt-50] [dependsOn:: mot-hrt-49] ^mot-hrt-50
  - kaynak:: [[F-0064 Canlı koşu paneli her ajanın işi, modeli, aşaması ve zaman çizelgesi]]
  - dosyalar:: eklenti/yh-harita/extension.js, harita/kokpit.js, tests/test_eklenti_canli_yuva.py
  - efor:: sonnet-medium
  - [x] **50a** Çizelge [id:: mot-hrt-50a] ^mot-hrt-50a
    - kaynak:: [[F-0064 Canlı koşu paneli her ajanın işi, modeli, aşaması ve zaman çizelgesi]]
    - efor:: sonnet-medium
    - oncelik:: P3
    - dosyalar:: eklenti/yh-harita/extension.js, harita/kokpit.js, tests/test_eklenti_canli_yuva.py
    - kanit:: test 347/347 OK (3 atlandı), bağlı 48 dosya; tests.test_eklenti_canli_yuva 12/12; uvx ruff check . temiz; mypy koşulamadı (Uygulama Denetimi os error 4551), motor/ değişmedi. kosOzeti son 20 olayı döndürür, canlı/duran/duraklatılmış bantta 'Bu koşuda ne oldu' listesi
  - [ ] **50b** Gerçek deneme [id:: mot-hrt-50b] [dependsOn:: mot-hrt-50a] ^mot-hrt-50b
    - kaynak:: [[F-0064 Canlı koşu paneli her ajanın işi, modeli, aşaması ve zaman çizelgesi]]
    - efor:: sonnet-medium
    - oncelik:: P3
    - dosyalar:: eklenti/yh-harita/extension.js, harita/kokpit.js, tests/test_eklenti_canli_yuva.py
- [?] **51a** Ana oturumda taslağı .claude/skills/mot-hrt/SKILL.md'ye kopyala (K-0307; işçiye korunan yol; taslak: C:/Users/USER/AppData/Local/Temp/claude/s/267804146028/scratchpad/skills/mot-hrt/SKILL.md) [id:: mot-hrt-51a] ^mot-hrt-51a
  - ust:: mot-hrt-51
  - efor:: sonnet-medium
  - oncelik:: P3
  - dosyalar:: .claude/skills/mot-hrt/SKILL.md
  - sade:: Hazır harita işi rehberi taslağını geçici klasörden kalıcı yerine taşı
  - kuyruk:: sonra
  - bulundu:: mot-hrt-51
  - soru:: MOT-HRT-51a Hazır harita işi rehberi taslağını geçici klasörden kalıcı yerine taşı: bu iş korunan dosyaya dokunuyor (.claude/skills/mot-hrt/SKILL.md). Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır); onaylıyor musun?
  - sorun:: S-0084
  - secenek:: Evet, yap: Hazır harita işi rehberi taslağını geçici klasörden kalıcı…
  - secenek:: Bekle: .claude/skills/mot-hrt/SKILL.md için önce planı göster
  - secenek:: Hayır: Hazır harita işi rehberi taslağını geçici klasörd… yapılmasın
  - oneri:: Evet, yap: Hazır harita işi rehberi taslağını geçici klasörden kalıcı…
- [ ] **53** Yeniden açılan alt madde, kendiliğinden kapanan üst maddeyi açmıyor [id:: mot-hrt-53] ^mot-hrt-53
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/islem.py,motor/yolharitasi/kos.py,tests/test_kos_canli_yuva.py
  - sade:: Birleşemeyen iş yeniden açılınca üstü bitmiş görünmeye devam ediyor ve tam takım kırılıyor
  - kuyruk:: sonra
  - bulundu:: mot-hrt-52
