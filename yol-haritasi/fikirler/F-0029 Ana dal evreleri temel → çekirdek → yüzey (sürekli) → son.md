---
tur: fikir
id: F-0029
durum: yerlesti
kaynak: kisi
tarih: 2026-11-29
boyut: M
merdiven: 5
dogrulandi: evet
maddeler: mot-cek-15, mot-cek-15a, mot-cek-15b, mot-cek-15c, mot-cek-15d, mot-cek-15e
ilerleme: 6/6
uygulandi: 2026-11-29
---
# F-0029 Ana dal evreleri: temel → çekirdek → yüzey (sürekli) → son

## Amaç

Ana dallar temel → çekirdek → yüzey → son sırasıyla yürüsün; UI/UX gibi sürekli dallar yeni iş alsa da son kapısını kilitlemesin.

## Kabul

`sirala` anahtarına evre girer (P0 / P1 ve kişi cevabıyla öne alınanlardan sonra, kritik yoldan önce; evresiz = çekirdek);
`surekli` dal son kapısını yalnız açık P0 / P1 ile tutar; şablonda kategori evreleri + proje türü profilleri (mobil, web, cli,
kütüphane, oyun); `yh hat dallar` önerisi evreyi taşır, tek turda onaylanır; `yh yarim sira` katman içinde evreyi kullanır.
Geçici harita testi: temel maddesi çekirdekten önce.

## Boyut gerekçesi

M: evre değerleri, sıra anahtarı, şablon profilleri, ana dal önerisi ve yarım proje sırası; hepsi var olan `anadal.py`,
`yh hat dallar` ve sıra motoru üstüne kurulur.

## İç tarama

- `yh sor benzer`: aynı iş yok.
- Sıra her çağrıda yeniden hesaplanıyor (`motor/yolharitasi/sira.py:sirala`); evre kavramı yok.
- Yeniden kullanılacak: `sira.faz_kapisi` / `plan_kapisi`, `anadal.py` + `yh hat dallar`.
- `yh sor ne_karar_verildi` (sıra, mimari): aynı konuda karar yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| github/spec-kit | 152666 | 2026-11-26 | MIT | ? | ? | uyarla | görev evreleri Setup → Foundational → hikâyeler (öncelik) → Polish |
| bmad-code-org/BMAD-METHOD | 55859 | 2026-11-28 | MIT | ? | ? | uyarla | Analiz → Plan → Çözüm → Uygulama; ad kullanılmaz (marka notu) |
| eyaltoledano/claude-task-master | 28563 | 2026-04-28 | MIT + Commons Clause | ? | ? | ilham | bağımlılıkla sıradaki iş; kopya yok; asıl kullanım F-0028 |

Tarama 2026-11-28, GitHub API (yıldız / son push / lisans). Dil ve uyum taramada kaydedilmedi.

## Sorgular

- `yh sor benzer`: ana dal sırası, evre, sürekli dal
- `yh sor ne_karar_verildi`: sıra, mimari
- GitHub API depo bilgisi: github/spec-kit, bmad-code-org/BMAD-METHOD, eyaltoledano/claude-task-master

## Seçilen yol

Uyarla (K-0142): 4 evre temel → çekirdek → yüzey (sürekli eklenebilir) → son. Yalnız son sert kapı (F-0028); ötekiler sıra
anahtarı. spec-kit ve BMAD'in evre sırası örnek; evre adları yh'nin.

## Neden hazırı değil

Sıra motorun kendi anahtarı (TASARIM §5); dış araçlar ayrı görev sistemi.

## Lisans

spec-kit MIT, BMAD MIT (marka notu: ad kullanılmaz): yalnız evre adı ve sırası örnek, lisans notuyla; kod kopyalanmaz.
claude-task-master (Commons Clause) yalnız ilham. İndirme kişiye sorulur (CLAUDE.md sınırı).

## Yapı taslağı

alan: MOT-CEK

- 1 Evre sırası | sade: Ana dallar temelden sona doğru mantıklı sırayla yürür.
  - 1a Evre değerleri ve surekli bayrağı; ayar okuma, yh dogrula | sade: Dört evre ve sürekli büyüyen dal bilgisi ayardan okunur, denetlenir.
  - 1b sira.anahtar içine evre sırası: P0 / P1 ve öne alınanlardan sonra, kritik yoldan önce; evresiz = çekirdek | sade: Sıradaki iş seçilirken işin evresi de hesaba katılır.
  - 1c sablonlar/yazilim/sablon.toml: kategori evreleri + evre_profil tablosu (mobil, web, cli, kütüphane, oyun) | sade: Proje türüne göre hazır evre düzeni şablonla gelir.
  - 1d yh hat dallar ekle --sablon ve dallar sor evreyi taşır; dallar uygula ayara yazar | sade: Ana dal önerisi evresiyle gelir, kişi tek seferde onaylar.
  - 1e yh yarim sira katman içinde evre kullanır; testler | sade: Yarım projede de sıra evreye göre kurulur; testler yazılır.

## Etki

`motor/yolharitasi/sira.py` (anahtar), ayar okuma, `yh dogrula`, `sablonlar/yazilim/sablon.toml`, `anadal.py` + `yh hat dallar`,
`yh yarim sira`; testler. F-0028'e bağlı; F-0031 buna bağlı (evre önerisi). Karar K-0142.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Çekirdek 2 — motorun çekirdeği#^mot-cek-15a|MOT-CEK-15a]], [[Çekirdek 2 — motorun çekirdeği#^mot-cek-15b|MOT-CEK-15b]], [[Çekirdek 2 — motorun çekirdeği#^mot-cek-15c|MOT-CEK-15c]], [[Çekirdek 2 — motorun çekirdeği#^mot-cek-15d|MOT-CEK-15d]], [[Çekirdek 2 — motorun çekirdeği#^mot-cek-15e|MOT-CEK-15e]], [[Çekirdek 2 — motorun çekirdeği#^mot-cek-15|MOT-CEK-15]]
<!-- /yh:baglar -->
