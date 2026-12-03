<!-- yh:uretildi bicim=1 · elle düzenleme: `yh uret` üstüne yazar -->
# Şimdi

yol-haritasi · %96 (695 / 723 yaprak) · güncellendi 2026-12-03T20:01:47+03:00

▶ **[[Plan yürütücü 15 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-93c|MOT-KOS-93c]]** Onarım sınırı: aynı hata iki kez olursa koşu tek ajana iner, sorun açılır, kişiye tek satır uyarı; test · sırada
  Motor › Plan yürütücü (15. parça) › 93 › 93c

## Sırada

1. [[Plan yürütücü 15 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-93c|MOT-KOS-93c]] Onarım sınırı: aynı hata iki kez olursa koşu tek ajana iner, sorun açılır, kişiye tek satır uyarı; test
2. [[Plan yürütücü 15 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-93d|MOT-KOS-93d]] Açılış kapısı ve rapor: sınama geçmeden ikinci yuva açılmaz; denetleyici ilk paralel işleri izleyip durum çıktısına satır yazar, test
3. [[Başlangıç hattı 15 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-119c|MOT-BAS-119c]] mot-bas skill'inin pakete bağlandığını uçtan uca kanıtla, S-0055'i kapat
4. [[Başlangıç hattı 16 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-120b|MOT-BAS-120b]] Ana oturum yönlendirmesini doğrula ve kapat (korunan yol işi işçiye gitmez)
5. [[Plan yürütücü 16 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-96|MOT-KOS-96]] Sağlık turunu sürücü döngüsüne bağla: işçi pid'i yuvaya yazılır, tur her birkaç dakikada koşar
6. [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-2a|MOT-AG-2a]] Sınama komutlu kilometre son maddede doğrulamaya geçer; kapı geç, koşullu ya da kal der, test
7. [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-2b|MOT-AG-2b]] Komutsuz kilometre eskisi gibi kapanır, devirde sınanmadı uyarısı, test
8. [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-2c|MOT-AG-2c]] Koşullu sonuç kişiye tek soru; bayraklı kapanışta bütünsel sınama önerisi, test
9. [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-10b|MOT-SRG-10b]] Alt ajan sonucu dosyaya, sohbete özet + yol; bulgu tekilleştirme ve sorgula biçimine birleştirme, test
10. [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-10c|MOT-SRG-10c]] `yh sorgula kayma`: MOT-VRM-5 taramasının dönemsel sunumu, fark başına "belge mi kod mu" sorusu

## Kişi kararı bekliyor

- [[Sorgu 4 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-17a|MOT-SRG-17a]] MOT-SRG-17a Hazır sorgu işi rehberi taslağını geçici klasörden kalıcı yerine taşı: bu iş korunan dosyaya dokunuyor (.claude/skills/mot-srg/SKILL.md). Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır); onaylıyor musun?

## Engelli

- [[Plan yürütücü 15 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-86|MOT-KOS-86]] Paralel güvence testi tam testte kararsız: hazırlık tutmazsa ikinci iş 'başka oturumda sürüyor' ile kalıyor · S-0056

## Açık sorunlar

- [[S-0055 Skill önerisi «mot-bas» iş türü tekrarlıyor]] (skill)
- [[S-0056 yh kos yazma sınırı aşıldı (motoryolharitasiesdong]] (engel)
- [[S-0064 Skill önerisi «mot-srg» iş türü tekrarlıyor]] (skill)
- [[S-0068 MOT-SRG-17a Hazır sorgu işi rehberi taslağını geçi]] (karar)

Biten / iptal yaprak: 703
