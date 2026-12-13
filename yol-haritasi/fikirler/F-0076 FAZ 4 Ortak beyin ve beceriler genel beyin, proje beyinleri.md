---
tur: fikir
id: F-0076
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
boyut: L
oncelik: hemen
merdiven: 2
dogrulandi: evet
maddeler: eko-byn-1, eko-byn-1a, eko-byn-1b, eko-byn-1c, eko-byn-2, eko-byn-2a, eko-byn-2b, eko-byn-2c, eko-byn-3, eko-byn-3a, eko-byn-4, eko-byn-4a
ilerleme: 12/12
uygulandi: 2026-12-11
---
# F-0076 FAZ 4 Ortak beyin ve beceriler: genel beyin, proje beyinleri, skills MCP hooks envanteri

## Amaç

Genel beyin + proje beyinleri; skills / MCP / hooks merkezi envanteri; ajan başına gereken beceri; yineleme raporu

## Kabul

- Genel beyin tek kaynakta (`eko/beyin/GENEL.md`); `C:\VAREZ-SIRKET\CLAUDE.md` onu yalnız `@` ile içe aktarır; üst dizin yükleme ve `@` içe aktarma resmî belgeyle doğrulanmış.
- `yh eko beyin denetle` her kayıtlı projeyi raporlar, hiçbir şey yazmaz.
- Yinelenen skill / hook listesi çıkar; otomatik silme yok.
- Ajan koşu paketi yalnız eşleşen skill / MCP adlarını taşır.

## Boyut gerekçesi

L: beyin modeli + denetim, skills / MCP / hooks envanteri ve yineleme, ajan eşlemesi, hook merkezi; her projede kişi onaylı fark önerisi.

## İç tarama

- Ders kapsamı zaten var: `kalip.py` `KAPSAMLAR = ("proje", "süreç", "genel-aday")` (MOT-VRM-7a, K-0178), test `tests/test_ders_kapsam.py`. 3a yalnız `ekosistem` ve `makine` değerlerini ekler, kopya açmaz.
- BEYİN yalnız okunur (K-0012); otomatik hatırlatma hook'u (`beyin.py hatirlat`) kullanıcı ayarında.
- Proje skill'leri `.claude/skills/` (mot-bas, mot-dzn, mot-kos, mot-prj, mot-srg); global kural: skill-creator ile kurulur, ajan başına ayrı CLAUDE.md yok.
- Global `~/.claude/CLAUDE.md` ile proje CLAUDE.md'leri arasında tekrar var; genel beyin bunu tek yere toplar.

## Dış tarama

Merdiven 2. basamakta durdu: Claude Code CLAUDE.md'yi üst dizinlerden yükler ve `@` içe aktarmayı destekler (platform yapıyor); envanter stdlib ile. Dış depo gerekmiyor.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer "beyin"`, `"skill"`, `"hook"`, `"ders kapsam"`: MOT-VRM-7a (ders kapsamı) bulundu ve genişletilir; ötekiler yok.

## Seçilen yol

Platformun CLAUDE.md yükleme ve `@` içe aktarması + stdlib envanter ve denetim komutları. Yazma her projede kişi onayıyla.

## Neden hazırı değil

Platform yükleme mekanizmasını verir; hangi projede hangi beynin eksik olduğunu, skill / hook yinelemesini ve ajan eşlemesini raporlayan bir araç yok. Küçük stdlib parçalar.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-BYN

- 1 Beyin modeli
  - 1a Genel beyin | sade: `eko/beyin/GENEL.md` (≤150 satır); kap CLAUDE.md yalnız `@` içe aktarır; üst dizin yükleme ve `@` resmî belgeyle doğrulanır | dosyalar: eko/beyin/GENEL.md
  - 1b Proje beyni şablonu ve denetim | sade: bölümler (amaç, mimari, yığın, giriş, modüller, kritik dosyalar, bağlı projeler, komutlar, kurallar, durum); `yh eko beyin denetle` yazmaz | sonra: 1a | dosyalar: motor/yolharitasi/eko/beyin.py, motor/yolharitasi/cli.py, tests/test_eko_beyin.py
  - 1c Proje beyinlerini güncelle | sade: proje başına fark önerisi; başka depoya yazma her projede kişi onayı | sonra: 1b | dosyalar: yol-haritasi/rapor/
- 2 Skills / MCP / Hooks kataloğu
  - 2a Envanter | sade: ~/.claude/skills, proje .claude/skills, eklenti skill'leri, settings hook'ları, MCP kayıtları; ad, kapsam, hash, makine; salt okunur | dosyalar: motor/yolharitasi/eko/yetenek.py, tests/test_eko_yetenek.py
  - 2b Yineleme | sade: aynı ad / hash / işlev → rapor; ortak skill tek kaynakta; otomatik silme yok | sonra: 2a | dosyalar: motor/yolharitasi/eko/yetenek.py, tests/test_eko_yetenek.py
  - 2c Ajan → beceri eşlemesi | sade: `yol-haritasi/eko/ajanlar.toml` (Modelleme, Yazılım, Altyapı, Araştırma, Dosya, Yönetim); koşu paketi yalnız eşleşen skill / MCP adını taşır | sonra: 2b | dosyalar: motor/yolharitasi/eko/yetenek.py, yol-haritasi/eko/ajanlar.toml, tests/test_eko_yetenek.py
- 3 Hafıza ve ders kapsamı | sonra: 1
  - 3a Kapsam genişler | sade: var olan `kapsam:` değerlerine (proje / süreç / genel-aday, MOT-VRM-7a) `ekosistem` ve `makine` eklenir; genel kurala otomatik dönmez; BEYİN yalnız okunur | dosyalar: motor/yolharitasi/kalip.py, tests/test_ders_kapsam.py
- 4 Hooks merkezi | sonra: 2
  - 4a Olay-hook eşlemesi | sade: hook yalnız ilgili olayda; yinelenen hook raporu; settings.json'a dokunmadan önce fark + onay | dosyalar: motor/yolharitasi/eko/yetenek.py, tests/test_eko_yetenek.py

## Etki

Bütün projeler aynı genel beyni okur, tekrar azalır. `.claude/` ve CLAUDE.md korunan yol: her değişiklik fark + kişi onayı. Dağılım: 1 ve 3 masaüstü, 2 ve 4 laptop.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-1a|EKO-BYN-1a]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-1b|EKO-BYN-1b]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-1c|EKO-BYN-1c]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-1|EKO-BYN-1]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-2a|EKO-BYN-2a]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-2b|EKO-BYN-2b]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-2c|EKO-BYN-2c]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-2|EKO-BYN-2]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-3a|EKO-BYN-3a]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-3|EKO-BYN-3]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-4a|EKO-BYN-4a]], [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-4|EKO-BYN-4]]
<!-- /yh:baglar -->
