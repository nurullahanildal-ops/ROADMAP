---
tur: fikir
id: F-0028
durum: yerlesti
kaynak: kisi
tarih: 2026-11-29
boyut: M
merdiven: 5
dogrulandi: evet
maddeler: mot-cek-14, mot-cek-14a, mot-cek-14b, mot-cek-14c, mot-cek-14d, mot-cek-14e
ilerleme: 6/6
uygulandi: 2026-11-29
---
# F-0028 Son iş kapısı: yayın gibi son işler proje bitmeden sıraya girmez

## Amaç

Yayın gibi son evre işleri kişi açmadan ya da proje bitmeden sıraya girmesin.

## Kabul

Bu depoda `yh sira` ilk 15'te YAY-HER yok; `yh sor neden_bekliyor YAY-HER-1n-2` → "son evre: proje bitmedi (N açık)";
`onay:: kişi`, `yh basla <ID> --zorla` ya da `yh evre ac son` sonrası sıraya girer; geçici haritada son dışı her yaprak bitince
son evre kendiliğinden girer. Test ile.

## Boyut gerekçesi

M: tek kapı, evre ayarı okuma, `yh evre` komutu, etiket ve testler; sıra motorunun var olan kapısına (`plan_kapisi`) eklenir,
yeni modül açılmaz.

## İç tarama

- `yh sor benzer`: aynı iş yok (yalnız MOT-BAS-32 "Kayıpsızlık güvencesi" adı benziyor, başka iş).
- Bugünkü kusurun kanıtı: `yh sira` 1. ve 2. sırada YAY-HER-1n-2 ile YAY-HER-1m var, proje %85.
- Sıra her çağrıda yeniden hesaplanıyor (`motor/yolharitasi/sira.py:sirala`), ama "son iş" kavramı yok.
- v0.1 kilometresi bitti, v1.0 (yayın) faz kapısı açık.
- Yeniden kullanılacak: `sira.faz_kapisi` / `plan_kapisi`.
- `yh sor ne_karar_verildi` (sıra, yayın): aynı konuda karar yok. İlgili eski karar K-0074 (yeni iş yayından önce) bu fikirle uyumlu.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| github/spec-kit | 152666 | 2026-11-26 | MIT | ? | ? | uyarla | görev evreleri Setup → Foundational → hikâyeler (öncelik) → Polish |
| eyaltoledano/claude-task-master | 28563 | 2026-04-28 | MIT + Commons Clause | ? | ? | ilham | bağımlılıkla sıradaki iş; kopya yok |
| bmad-code-org/BMAD-METHOD | 55859 | 2026-11-28 | MIT | ? | ? | ilham | evre sırası Analiz → Plan → Çözüm → Uygulama; asıl kullanım F-0029 ve F-0031; ad kullanılmaz (marka notu) |

Tarama 2026-11-28, GitHub API (yıldız / son push / lisans). Dil ve uyum taramada kaydedilmedi.

## Sorgular

- `yh sor benzer`: son iş, yayın kapısı, sıra
- `yh sor ne_karar_verildi`: sıra, yayın
- GitHub API depo bilgisi: github/spec-kit, eyaltoledano/claude-task-master, bmad-code-org/BMAD-METHOD

## Seçilen yol

Kendimiz, en küçük yapı: sıra motorunun var olan kapısına son evre kapısı eklenir; evre sırası için spec-kit örnek alınır.

## Neden hazırı değil

Sıra motorun kendi anahtarı (TASARIM §5); dış araçlar ayrı görev sistemi.

## Lisans

spec-kit MIT: yalnız evre sırası örnek, lisans notuyla; kod kopyalanmaz. claude-task-master (Commons Clause) ve BMAD yalnız ilham.
İndirme kişiye sorulur (CLAUDE.md sınırı).

## Yapı taslağı

alan: MOT-CEK

- 1 Son evre kapısı | sade: Yayın gibi son işler proje bitmeden sıraya girmez.
  - 1a Evre ayarı: kategori tablosunda evre, alan ön bilgisi evre, madde evre alanı; geçersiz değeri yh dogrula uyarır | sade: Her işin hangi evrede olduğu ayardan okunur; yanlış değer uyarılır.
  - 1b sira.son_kapisi, plan_kapisi içinde: son evre maddesi son dışı açık yaprak varken bekler; onay kişi ve evre_acildi olayı geçirir | sade: Başka açık iş varken son evre işi bekler; kişi açarsa sıraya girer.
  - 1c yh evre ac / kapat EVRE + neden_bekliyor ve devir kartı metni | sade: Kişi son evreyi tek komutla açar; neden beklediği Türkçe yazılır.
  - 1d Bu depoda Yayın kategorisi evre = son; Roadmap ve panoda son evre etiketi | sade: Bu projede yayın işleri son evre sayılır ve panoda öyle görünür.
  - 1e Testler: kapı, açma yolları, proje bitince kendiliğinden girme | sade: Kapının, açma yollarının ve kendiliğinden açılmanın testleri yazılır.

## Etki

`motor/yolharitasi/sira.py` (`plan_kapisi` içinde son kapısı), ayar okuma, `yh dogrula`, yeni `yh evre` komutu, `neden_bekliyor`
ve devir kartı metni; bu depoda Yayın kategorisi ayarı; testler. F-0029 buna bağlı; F-0030'un son denetim maddesi bu kapıya
bağlı. Karar K-0142.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Çekirdek 2 — motorun çekirdeği#^mot-cek-14a|MOT-CEK-14a]], [[Çekirdek 2 — motorun çekirdeği#^mot-cek-14b|MOT-CEK-14b]], [[Çekirdek 2 — motorun çekirdeği#^mot-cek-14c|MOT-CEK-14c]], [[Çekirdek 2 — motorun çekirdeği#^mot-cek-14d|MOT-CEK-14d]], [[Çekirdek 2 — motorun çekirdeği#^mot-cek-14e|MOT-CEK-14e]], [[Çekirdek 2 — motorun çekirdeği#^mot-cek-14|MOT-CEK-14]]
<!-- /yh:baglar -->
