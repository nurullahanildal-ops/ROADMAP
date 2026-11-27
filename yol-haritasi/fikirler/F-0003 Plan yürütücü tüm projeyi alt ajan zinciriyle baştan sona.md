---
tur: fikir
id: F-0003
durum: yerlesti
kaynak: kisi
tarih: 2026-11-26
boyut: XL
dogrulandi: evet
maddeler: mot-kos-1, mot-kos-1a, mot-kos-1b, mot-kos-1c, mot-kos-1d, mot-kos-1e, mot-kos-1f, mot-kos-1g, mot-kos-1h, mot-kos-1i
ilerleme: 10/10
uygulandi: 2026-11-27
---
# F-0003 Plan yürütücü: tüm projeyi alt ajan zinciriyle baştan sona

## Amaç

Kurulumdan sonra yh planı baştan sona madde madde yürütsün: ince orkestratör sohbet, her madde taze bağlamlı alt ajan, model ve efor tablodan; kişi gerekene kadar durmaz; GitHub'dan herkes kurar

## Kabul

- `yh kos sonraki`: sıradaki tek maddenin iş paketini verir (ID, model, efor, görev, dosyalar, doğrulama komutu; ≤ 2 KB) ya da `DUR` + neden (kapı, soru, kişi, plan bitti). Kapılar `sira.kapi(otomatik=True)` ve `bekleme_nedeni`'ni kullanır; yeni kapı yazılmaz (test).
- `yh kos kaydet <ID>`: alt ajanın işini doğrular (madde kapandı mı, doğrulama komutu geçti mi). Başarısızsa deneme sayısı artar; ikinci denemede dur ve `yh sorun` aç, efor bir kademe yükselir (`devir.efor_sec` zaten yapıyor) (test).
- Alt ajan sözleşmesi `reference/kos.md`: giriş = paket; çıkış ≤ 5 satır; commit / push yok; yazma yalnız maddenin dosyalarına; ağ ve kurulum yok.
- `/yh-kos` komutu: orkestratör döngüsü paketi alır, Agent aracıyla paketteki model ve eforla alt ajan başlatır, 5 satırlık sonucu `kaydet`'e verir. Ana sohbet her turda yalnız paket + 5 satır taşır.
- Durma (K-0014): `kisi::`, §8 onayı, korunan yol, süzgeçten SOR, ikinci başarısız deneme, ya da ana sohbet bağlamı ≥ %70 olunca durur. Soruları toplu sorar; bağlam eşiğinde `yh devir` kartı verir, kişi `/clear` + `/yh-kos` yazar.
- Ölçüm: ana sohbet baytı / madde, kartla elle yürütme ile zincir yürütme aynı 5 maddede karşılaştırılır (ölçüm … sayı). Token tasarrufu iddiası bu ölçümle yazılır.
- Kurulum: `yh-kur` bitince `yh-kos` hazırdır. `kur_kullanici.py` komutu kullanıcı düzeyine (genel), `yh-kur` projeye (proje bazlı) koyar (K-0003). GitHub deposundan kurulum Yayın alanıyla birleşir (K-0007: önce özel).
- Gerçek deneme: boş örnek projede kurulumdan plan sonuna kadar zincir; kişi gözetiminde bir kez.
- İlk iş bir deney: Agent aracının `model` ve `effort` parametreleri alt ajanda gerçekten uygulanıyor mu, alt ajan iç içe ajan çağırabiliyor mu. Doğrulanmadan sözleşme yazılmaz.

## Boyut gerekçesi

XL (K-0015): üç parça var. Motor tarafı (`kos` komutu, kayıt, durma kuralı), skill tarafı (komut, alt ajan sözleşmesi, orkestratör döngüsü) ve kanıt tarafı (ölçüm, gerçek deneme). Hat, faz, devir, efor tablosu ve `yh-kur` hazır; eksik olan bunları tek döngüde bağlayan yürütücü ve alt ajan davranışının doğrulanması.

## İç tarama

- `yh sor benzer`: haritada benzer kayıt yok.
- `sira.py:41` `kapi(otomatik=True)` ve `sira.py:109` `bekleme_nedeni(otomatik)`: "otomatik sürücü" için kapılar zaten yazılmış; kişi alanı, korunan yol, kişi kategorisi, plan kapısı, dal kapısı. Yürütücü yalnız bunları çağırır.
- `devir.py:41` `efor_sec`: maddenin / alanın / kategorinin efor kademesi, sorunlu maddede +1, `boyut L` en az Opus · high. Paketteki model ve efor buradan gelir.
- `devir.py:120` `kart` ve `katman.maliyet_yaz` (Stop kancası): bağlam yüzdesi var; ≥ %70 eşiği ayarlanır.
- `commands/yh.md`, `yh-agir.md`, `yh-fikir.md`: komut kalıbı hazır; `yh-kos.md` aynı kalıpta.
- `kur_kullanici.py` ve `yh-kur` skill'i: kurulum yolları var (K-0003); yürütücü bunlara komut dosyası ekler.
- TASARIM §9 "model seçimini otomatikleştirmek (Y4'te denenecek)": sohbet modelini komut ön bilgisi seçiyor, efor seçilemiyor. Alt ajan yolu bu sınırı aşar.
- TASARIM satır 103 `otonom_kapsam` ve §8 süzgeç: zincir bunlara tabi; yeni onay kuralı yok.
- Kurulu platform: Claude Code `Agent` aracı alt ajana `model` verir; `effort` yalnız kişi açıkça istediğinde verilir (bu komut o açık istektir). Kurulu `subagent-driven-development` skill'i (superpowers) aynı fikri plan görevleri için yapar ama yh haritasını, kapılarını ve eforunu bilmez.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| obra/superpowers | 327181 | 2026-11-26 | MIT | Shell | 2 | ilham | kurulu skill seti; plan görevlerini alt ajanlarla yürütme fikri; yh haritası ve kapıları yok, yh tek kaynak kalır |
| snarktank/ralph | 22350 | 2026-02-02 | MIT | TypeScript | 2 | ilham | PRD maddeleri bitene kadar tekrar eden döngü; "taze bağlam her turda" fikri; dış döngü yolu K-0013'te seçilmedi |
| frankbria/ralph-claude-code | 9741 | 2026-11-26 | MIT | Shell | 1 | ilham | dış kabuk döngüsü + çıkış algılama; çıkış algılama kuralları durma koşullarına ilham |
| gsd-build/get-shit-done | 64120 | 2026-05-31 | MIT | JavaScript | 2 | ilham | bağlam mühendisliği, faz başına taze bağlam; arşivlenmiş, kod alınmaz |
| github/spec-kit | 151471 | 2026-11-25 | MIT | Python | 1 | ilham | spec → plan → görev → uygula hattı; yh `hat` ve `faz` bunu zaten karşılıyor |
| eyaltoledano/claude-task-master | 28554 | 2026-04-28 | NOASSERTION | JavaScript | 1 | reddet | görev yönetimi + MCP sunucusu; Node bağımlılığı, lisans belirsiz |
| bmad-code-org/BMAD-METHOD | 55780 | 2026-11-26 | NOASSERTION | Python | 1 | reddet | çok kişilikli çevik yöntem; yh'nin tek haritasıyla çakışır, lisans belirsiz |
| ruvnet/ruflo | 82470 | 2026-11-26 | MIT | TypeScript | 0 | reddet | sürü / vektör hafıza harness'i; stdlib kuralına ve tek kaynak haritaya uymaz |

Uyum puanları yalnız GitHub açıklaması, kurulu skill açıklaması ve kimlik bilgisine dayanır; depo kodu okunmadı, indirilmedi.

## Sorgular

- GitHub API (`gh api repos/<sahip>/<ad>`): yıldız, son push, lisans, dil, arşiv durumu, açıklama; kod indirilmedi.
- Aday seçimi: Claude Code için "autonomous loop", "fresh context per task", "spec-driven" kalıpları (yerel bilgi; arama sorgusu çalıştırılmadı).

## Seçilen yol

Alt ajan zinciri (K-0013) + kişi gerekene kadar (K-0014). Motor yalnız ne yapılacağını söyler ve sonucu doğrular; Claude'un kendisi bir şey çalıştırmaz: `kos sonraki` paketi verir, orkestratör alt ajanı başlatır, `kos kaydet` sonucu kapıdan geçirir. Bu bölünme kanıtı koddan alır (doğrulama komutu), alt ajanın sözünden değil. Ralph'tan "her tur taze bağlam, ilerleme dosyada", superpowers'tan "plan görevi başına alt ajan" fikri alınır; ikisinin de kodu alınmaz.

## Neden hazırı değil

Hazırlar ya kendi plan biçimini ister (PRD json, spec dosyaları, görev MCP'si) ya da dış kabuk döngüsüdür; yh'nin haritasını, kapılarını (kişi, korunan yol, plan, dal), efor tablosunu ve kanıtlı kapanışı bilmezler. Kurulu `subagent-driven-development` haritasız çalışır. Eksik olan: haritadan paket çıkaran, kapıları koruyan ve sonucu doğrulama komutuyla kapatan ince katman.

## Lisans

Hiçbir depodan kod alınmıyor; yalnız fikir. Lisansı NOASSERTION olanlar (task-master, BMAD) zaten reddedildi.

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · dependsOn / kilometre / efor -->

alan: MOT-KOS
- 1 Plan yürütücü: alt ajan zinciri, kişi gerekene kadar (F-0003)
  - 1a Deney: Agent `model` ve `effort` alt ajanda uygulanıyor mu, alt ajan iç içe ajan çağırıyor mu; sonuç `reference/kos.md` girişine yazılır (ölçüm)
  - 1b `yh kos sonraki`: iş paketi ≤ 2 KB ya da DUR + neden; kapılar `sira.kapi(otomatik=True)` (test)
  - 1c `yh kos kaydet <ID>`: sonucu doğrular, deneme sayar, ikinci başarısızlıkta durur + sorun açar, efor +1 (test)
  - 1d Alt ajan sözleşmesi `reference/kos.md`: giriş paket, çıkış ≤ 5 satır, commit / push / ağ yok, yazma kapsamı maddenin dosyaları
  - 1e `/yh-kos` komutu + SKILL.md orkestratör döngüsü; bağlam ≥ %70 → devir kartı ve dur
  - 1f Durma toplu sorusu: kişi gereken maddeler tek turda (`yh sor bekleyen_sorular`) ve devamda zincir kaldığı yerden sürer (test)
  - 1g Kurulum: `kur_kullanici.py` genel, `yh-kur` proje bazlı `yh-kos` komutunu koyar; var olan dosyaya dokunmaz (test)
  - 1h Ölçüm: aynı 5 madde elle kart ile ve zincirle; ana sohbet baytı / madde karşılaştırması, TASARIM'a yazılır (ölçüm)
  - 1i Uçtan uca: boş örnek projede kurulumdan plan sonuna zincir, kişi gözetiminde (kişi: …)

## Etki

- Yeni alan MOT-KOS (Motor); `yh-kur` (EKL-KUR) kurulum çıktısı değişir (yeni komut dosyası).
- YAY-HER-1: GitHub'dan genel kurulum artık yürütücüyü de taşır (K-0007: önce özel).
- TASARIM'a yeni bölüm (yürütücü, alt ajan sözleşmesi) 1d ile birlikte yazılır; §9'daki "model seçimini otomatikleştirmek" notu buraya bağlanır.
- Alt ajan commit / push yapmaz; commit ve push kuralı (depo CLAUDE.md, §8) değişmez.
- Kişiye düşen: 1a deneyinin sonucu zinciri belirler; 1i gözetim.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-1a|MOT-KOS-1a]], [[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-1b|MOT-KOS-1b]], [[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-1c|MOT-KOS-1c]], [[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-1d|MOT-KOS-1d]], [[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-1e|MOT-KOS-1e]], [[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-1f|MOT-KOS-1f]], [[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-1g|MOT-KOS-1g]], [[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-1h|MOT-KOS-1h]], [[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-1i|MOT-KOS-1i]], [[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-1|MOT-KOS-1]]
<!-- /yh:baglar -->
