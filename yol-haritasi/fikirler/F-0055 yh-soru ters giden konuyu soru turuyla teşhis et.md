---
tur: fikir
id: F-0055
durum: yerlesti
kaynak: kisi
tarih: 2026-12-03
boyut: M
merdiven: 1
oncelik: hemen
dogrulandi: evet
maddeler: mot-srg-13, mot-srg-13a, mot-srg-13b, mot-srg-14, mot-srg-14a, mot-srg-15, mot-srg-15a, mot-srg-15b, mot-srg-16, mot-srg-16a
ilerleme: 10/10
uygulandi: 2026-12-03
---
# F-0055 yh-soru: ters giden konuyu soru turuyla teşhis et, çözümü yh-fikir'e devret

## Amaç

Kişi ters giden bir konuyu (yavaşlık, tekrar eden hata, şaşan plan) /yh-soru ile anlatır; yh önce olay günlüğü ve ölçümle kanıt toplar, kısa soru turuyla kök nedeni bulur, çözüm yolunu yazar, sonunda yh fikir kartını kendisi açıp yh-fikir akışına (araştır, doğrula, yerleştir) devreder.

## Kabul

- `/yh-soru "<şikâyet>"` tek akışta yürür: `yh teshis` en çok 4 KB, jeton harcamayan kanıt özeti verir; her ölçü `olaylar.jsonl:satır` kanıtı taşır.
- Model kök nedeni kanıtlı JSON bulgu olarak yazar; bulgular sorgula kaydına `mercek: teshis` ile girer, kanıtsız düşer.
- Kişi çözümü seçer (en çok 4 soru, süzgeçten); `yh sorgula uygula --cevap S-x=fikir` karar yazar ve düzeltme maddesi yerine F-NNNN fikir kartı açar; çıktı `/yh-fikir F-NNNN` önerir.
- 2026-12-03 yavaşlık vakası küçültülmüş olay günlüğüyle yeniden üretilir: süre artışı, ekleme ≈ bitirme, boşa deneme, dosya isabeti bulguları çıkar.

## Boyut gerekçesi

M: bir yeni motor modülü (teşhis özeti), sorgula uygula'ya bir cevap türü, bir komut dosyası ve belge satırları. Kayıt, süzgeç, karar ve fikir hattı hazır.

## İç tarama

- `sorgu.bulgu_kaydet` (motor/yolharitasi/sorgu.py:97): JSON bulgu süzer, kanıtsızı düşürür, mercek serbest; yeniden kullanılır.
- `yh sorgula uygula --cevap` (motor/yolharitasi/sorgu_uygula.py): cevaptan karar + düzeltme maddesi; `=fikir` türü eklenir.
- `yh kos olcum` / `olcum.py`: kademe başına süre, jeton, araç; teşhis özeti bu ölçüleri gün eğilimiyle genişletir.
- `yh fikir "<başlık>" --amac …`: kart açar; devir bunu çağırır.
- `yh sor benzer`: aynı iş yok ("Benzer kayıt yok").
- 2026-12-03 elle teşhis (bu oturum): gün başına bitti/ekle, kos_kaydet süre/jeton eğilimi, kos_deneme boşa süre, isabet, kos_sur_bitti nedenleri; betikler teşhis modülünün çekirdeği olur.
- İlgili açık işler: MOT-SRG-12 (uygula alan seçimi, aynı dosya: önce o biter), MOT-KOS-91 (dosya isabeti), F-0054 4a (plan isabeti).

## Dış tarama

Merdiven basamak 1'de durdu (projede var); dış tarama gerekmez.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- K-0231: yh-soru teşhis eder, fikir kartını kendisi açıp yh-fikir'e devreder.
- K-0237: kanıt motor komutundan (jetonsuz).
- K-0238: bulgular sorgula kaydına (`mercek: teshis`).
- K-0239: öncelik hemen.

## Seçilen yol

İç yapı: teşhis özeti motorda, kök neden modelde, kayıt + karar sorgulada, plan fikir hattında. Yeni kayıt dosyası yok.

## Neden hazırı değil

Hazır olan (sorgula, fikir, olcum) yeniden kullanılıyor; eksik yalnız olay günlüğünden şikâyete göre kanıt özeti ve sorgula cevabını fikre bağlayan adım.

## Lisans

Yeni bağımlılık yok (standart kitaplık).

## Yapı taslağı

alan: MOT-SRG

- 1 Teşhis özeti komutu: olay günlüğü ve arşivden jetonsuz kanıt özeti
  - 1a Ölçüm çekirdeği: gün başına ekleme / bitirme, iş başına süre ve jeton eğilimi, boşa deneme, dosya isabeti, durma nedenleri, alan dağılımı, tekrar eden bayraklar, test | sade: Bir şey ters gidince motor olay kaydından ölçüleri kendisi çıkarır. | dosyalar: motor/yolharitasi/teshis.py, tests/test_teshis_1a.py
  - 1b Metin özeti en çok 4 KB, her ölçü satır kanıtlı, konu sözcüğüne göre ilgili ölçü önde; komut satırı girişi, test | sade: Kanıt kısa bir özet olarak gelir, şikâyetle ilgili ölçü en üstte. | dosyalar: motor/yolharitasi/teshis.py, motor/yolharitasi/cli.py, tests/test_teshis_1b.py
- 2 Sorgula cevabından fikre
  - 2a Fikir cevabı karar yazar, düzeltme maddesi yerine fikir kartı açar (amaç öneri, iç tarama bulgu kanıtı), test | sade: Seçilen çözüm tek iş değil, planlanacak bir fikir kartı olarak açılır. | dosyalar: motor/yolharitasi/sorgu_uygula.py, tests/test_sorgu_fikir_f55.py
- 3 Komut ve belge | sonra: 2
  - 3a Komut dosyası: plan kipi, teşhis özeti, kök neden bulgusu, soru turu, fikre devir; komut listesi girişi, test | sade: Kişi tek komutla ters giden konuyu anlatır, yh teşhis edip plana bağlar. | dosyalar: commands/yh-soru.md, motor/yolharitasi/komutlar.py
  - 3b Belge: README iki dilde, tasarım belgesi komut tablosu, skill niyet satırı | sade: Yeni komut belgelerde ve komut listesinde görünür. | dosyalar: README.md, README.en.md, docs/TASARIM.md, skills/yh/SKILL.md
- 4 Uçtan uca | sonra: 3
  - 4a 2026-12-03 yavaşlık vakasının küçültülmüş olay günlüğüyle teşhis, bulgu, fikir cevabı ve açık kart zinciri sınanır, test | sade: Bugünkü yavaşlık vakası baştan sona komutla yeniden bulunur. | dosyalar: tests/test_yh_soru_uctan_uca.py

## Etki

Elle yapılan teşhis (bu oturumda ~10 betik, uzun sohbet) tek komuta iner; ters giden konu kanıtla bulunur ve plana bağlanır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Sorgu 3 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-13a|MOT-SRG-13a]], [[Sorgu 3 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-13b|MOT-SRG-13b]], [[Sorgu 3 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-13|MOT-SRG-13]], [[Sorgu 3 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-14a|MOT-SRG-14a]], [[Sorgu 3 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-14|MOT-SRG-14]], [[Sorgu 3 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-15a|MOT-SRG-15a]], [[Sorgu 3 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-15b|MOT-SRG-15b]], [[Sorgu 3 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-15|MOT-SRG-15]], [[Sorgu 3 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-16a|MOT-SRG-16a]], [[Sorgu 3 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-16|MOT-SRG-16]]
<!-- /yh:baglar -->
