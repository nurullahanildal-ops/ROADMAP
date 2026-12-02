---
tur: fikir
id: F-0051
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: M
merdiven: 2
dogrulandi: evet
maddeler: mot-kos-64, mot-kos-64a, mot-kos-64b, mot-kos-64c
ilerleme: 4/4
uygulandi: 2026-12-02
---
# F-0051 Skill yaşam döngüsü: işe göre üret, ölç, engelleyeni yakala

## Amaç

İş türüne göre proje skill'i skill-creator ile üretilsin, skill'lerin sonuca etkisi ölçülsün, zarar vereni kişiye sorarak güncellensin

## Kabul

- Skill sağlığı: `olcum.py` oturum başına skill sayımı madde sonucuyla (bitti / kapanmadı / deneme / jeton) birleşir; skill başına
  başarısızlık oranı ve ortalama jeton; eşik aşılırsa `yh sorun --tur skill` açılır ve süzgeçli soru "bu skill güncellensin mi?" (test).
- Skill önerisi: aynı iş türünde ≥ 3 madde ya da aynı konuda ≥ 2 ders var ve uygun kurulu skill yoksa "skill-creator ile proje
  skill'i üret" önerisi kişiye gider (test).
- İşçi paketine maddenin `skill::` alanı girer; ajan başına CLAUDE.md açılmaz (K-0208, genel kural) (test).
- Hat skill aşamasına eksik skill için "skill-creator ile üret" seçeneği.
- `.claude/skills` korunan yol: skill'i ana oturum kişi onayıyla yazar; kos işçisi yazmaz.

## Boyut gerekçesi

M: ölçüm birleştirme + eşik + öneri kuralı + paket alanı + hat seçeneği; skill üretiminin kendisi skill-creator'da.

## İç tarama

- `olcum.py` skill çağrısını sayar (araç denetimi); F-0037 kullanılmayanı kapatmayı önerir, zarar vereni ölçmez.
- Hat skill aşaması kurulu skill'i bulur, eksik için kurulum sorar; üretim seçeneği yok.
- İşçi paketi `skill::` taşımaz.
- `yh sor benzer`: benzer kayıt yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| anthropics/claude-plugins-official | 48838 | 2026-12-01 | Apache-2.0 | Python / Markdown | 3 | kullan | skill-creator: üret, eval, kıyas, açıklama iyileştir |
| skogai/skogai-pm | 1 | 2026-08-11 | MPL-2.0 | Markdown / JS | 2 | ilham | rol başına skill seti (planlayıcı / yönetici / işçi) ve ortak kurallar bloğu |
| shiquda/roadmap-skill | 81 | 2026-03-18 | MIT | TS | 1 | ilham | işe göre ayrı skill'ler (akış, plan görünümü, web) |
| ma-pmo/ma-pmo-ext | 0 | 2026-11-29 | AGPL-3.0 | Python | 1 | ilham | ajan eklentileri ve ajan işletme ölçümü |
| gannonh/agent-pm | 31 | 2025-10-27 | MIT | TS | 0 | reddet | skill yok, MCP |

Liste kaynağı: serbest (kişinin verdiği bağlantı; K-0207). Depolar GitHub API ile okundu, indirilmedi.

## Sorgular

- skill lifecycle evaluation agent performance
- per agent role skills shared rules

## Seçilen yol

Kullan: skill üretimi ve eval skill-creator ile; yh yalnız ölçer, önerir ve kişiye sorar.

## Neden hazırı değil

skill-creator hangi skill'in proje maddelerinde zarar verdiğini bilmez; bu sinyal yh ölçümünde.

## Lisans

skill-creator Apache-2.0: eklenti olarak kullanılır, kopyalanmaz. Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-KOS

- 1 Skill yaşam döngüsü | sade: İşe göre yardımcı beceriler üretilir, işe etkisi ölçülür, zarar veren kişiye sorularak düzeltilir.
  - 1a Skill sağlığı ölçümü ve eşikte kişiye güncelleme sorusu, test | sade: Bir beceri kullanılan işlerde başarısızlık artarsa kayıt açılır ve kişiye güncellensin mi diye sorulur.
  - 1b Tekrarlayan iş türünde skill üretme önerisi, test | sade: Aynı tür iş sık tekrarlanıyor ve uygun beceri yoksa projeye özel beceri üretilmesi önerilir.
  - 1c İşçi paketine işe uygun skill adı ve hat seçeneği, test | sade: İşi yapan yardımcıya işine uygun beceri adı verilir; başlangıç hattı eksik beceriyi üretmeyi de önerir.

## Etki

Skill'ler modelle birlikte gelişir; kötü sonuç veren skill kanıtla yakalanır, kişi onayıyla düzelir.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-64a|MOT-KOS-64a]], [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-64b|MOT-KOS-64b]], [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-64c|MOT-KOS-64c]], [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-64|MOT-KOS-64]]
<!-- /yh:baglar -->
