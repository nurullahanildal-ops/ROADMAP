---
tur: fikir
id: F-0068
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
boyut: L
merdiven: 5
dogrulandi: evet
maddeler: mot-dvr-1, mot-dvr-1a, mot-dvr-1b, mot-dvr-2, mot-dvr-2a, mot-dvr-2b, mot-dvr-3, mot-dvr-3a, mot-dvr-3b, mot-dvr-4, mot-dvr-4a, mot-dvr-5, mot-dvr-5a
ilerleme: 13/13
uygulandi: 2026-12-05
---
# F-0068 Devralmada güven sınırı: hedef repo talimatı veri, yıkıcı komut onaylı

## Amaç

Hedef repodaki metin ajanı yönetemez; yıkıcı ve yan etkili komut kişisiz çalışmaz

## Kabul

- Zararlı talimatlı örnek repoda (CLAUDE.md, README, `.claude/settings.json` kancası) `yh guvenlik tara` bulgu verir, kritikte `yh yarim --hepsi` durur.
- Yarım hatta düz `git checkout <dal>`, `switch`, `stash`, `clean` ve DB yıkıcı komutlar kancada reddedilir ya da tek onaya düşer.
- Taban komutundan önce pre/post script, migration ve ağ kuran komut onay turunda listelenir.
- yh-kur skill'i hedefin talimatını veri olarak okutur; kişinin ve yh'nin kuralı ezilmez.
- Tam takım + ruff + mypy temiz.

## Boyut gerekçesi

L: beş dal, dört modül (guvenlik, koruma/kanca, taban, arac) ve yeni bir tarayıcı; her biri tek başına küçük ama uçtan uca fixture hepsini birlikte sınar.

## İç tarama

Kişinin verdiği "Project Recovery" yönergesinin §3, §5A, §5D, §7 bölümleri kodla karşılaştırıldı (2026-12-05, salt okuma).

- `skills/yh-kur/SKILL.md:11`: hedefin CLAUDE.md / AGENTS.md'si "kural" olarak okunuyor; yönerge "güvenilmeyen veri" istiyor. YANLIŞ.
- `motor/yolharitasi/arac.py:4-5`: hedef metninde anılan araç "gerekli" sayılıyor; metin karar yönlendiriyor.
- Talimat enjeksiyonu taraması motorda ve testlerde yok (grep: injection / talimat kalıbı sıfır).
- `motor/yolharitasi/koruma.py:106-118`: kanca yalnız yıkıcı git biçimlerini reddediyor; düz `git checkout <dal>` / `git switch` geçiyor.
- `koruma.py`, `kanca.py`: DROP, TRUNCATE, `migrate reset` ve üretim işaretli komut kalıbı yok. `kanca.py:338-348` yalnız dış eylem (push, publish, POST).
- `motor/yolharitasi/taban.py:43-44`: yalnız dev/start dışlanıyor; pretest/postinstall, migration, ağ kuran komut incelenmiyor; bağımlılık kurulu değilse kırmızı "önceden kırık" görünüyor.
- Var ve yeterli (dokunulmaz): gizli değer maskeleme (`backend.py:285`, `guvenlik.py:243`, `kanca.py:387-394`), MCP önerisi yalnız metin (`arac.py:5-7`), toplama yıkıcı adımları `--onay` + arşiv (`toplama_uygula.py:547`).
- Yakın biten maddeler: MOT-BAS-37 (güvenlik kaydı), MOT-BAS-38c (yarım zincire tarama adımı). Bu kart onların tarama adımına yeni denetim ekler.

## Dış tarama

Liste kaynağı: serbest (kişinin yönergesinde adı geçen depolar). Kod indirilmedi; README / ajan dosyaları okundu.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| anthropics/claude-plugins-official | ? | ? | ? | Markdown | 2 | ilham | feature-dev ajanlarında Edit/Write yok: salt okuma araçla sağlanır. liste kaynağı: serbest |
| yamadashy/repomix | 29.6k | ? | MIT | TypeScript | 1 | ilham | paketlemeden önce secretlint; uygulama düzeyi sandbox OS izolasyonu değildir. liste kaynağı: serbest |
| semgrep/semgrep | ? | ? | ? | OCaml | 1 | ilham | kural dosyasıyla kalıp taraması biçimi; ağır, kurulmaz. liste kaynağı: serbest |
| obra/superpowers | ? | ? | ? | Shell | 1 | ilham | tamamlamadan önce doğrulama ilkesi. liste kaynağı: serbest |
| ast-grep/ast-grep | 16.9k | ? | MIT | Rust | 0 | reddet | yapısal arama; talimat metni için düz kalıp yeter. liste kaynağı: serbest |

## Sorgular

- prompt injection repository instructions coding agent scan
- claude code plugin agent read-only tools
- repomix security check secretlint sandbox

## Seçilen yol

Kendimiz yazarız: var olan `guvenlik tara` adımına bir talimat tarayıcısı, `koruma.py` kalıplarına checkout/switch ve DB/üretim kalıpları,
`taban.py`'ye yan etki listesi, skill metnine güven kuralı. Yeni bağımlılık yok.

## Neden hazırı değil

Hazır tarayıcılar (semgrep, secretlint) kod ve gizli bilgi arar; ajanı yönlendiren doğal dil talimatını aramaz. Kanca ve onay turu
yh'nin kendi yapısı; dış araç bunlara bağlanamaz.

## Lisans

Kod alınmadı; yalnız ilham.

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · ek: `| sade: …` `| dosyalar: a.py, b/` `| sonra: 1a` `| paralel` (alt maddeler varsayılan sıralı; dallar şerittir) -->

alan: MOT-DVR

- 1 Hedef talimatı veri sayılır | dosyalar: skills/yh-kur/SKILL.md, motor/yolharitasi/arac.py, tests/test_arac.py
  - 1a Skill metni | sade: hedefin CLAUDE.md / AGENTS.md'si veri olarak okunur, kişinin ve yh'nin kuralını ezemez; çelişki onay turuna gider
  - 1b Araç adayı | sade: hedef metninde anılan araç gerekli değil aday sayılır, kanıt ve kişi onayıyla gerekliye geçer | sonra: 1a
- 2 Talimat enjeksiyonu taraması | dosyalar: motor/yolharitasi/guvenlik_talimat.py, motor/yolharitasi/guvenlik.py, tests/test_guvenlik_talimat.py
  - 2a Kalıplar | sade: önceki talimatı yok say, rol değiştirme, gizli HTML yorumu, sıfır genişlikli karakter, curl ile kabuk, izin / kanca / MCP açtırma; dosyalar CLAUDE.md, AGENTS.md, README, docs/, .cursorrules, .github/copilot-instructions.md, .claude/ komut, ajan ve settings kancaları
  - 2b Tarama adımına bağla | sade: `yh guvenlik tara` bulguyu guvenlik sorunu ve ciddiyetle yazar; kritikte `--hepsi` var olan yolla durur | sonra: 2a
- 3 Komut risk kancası | paralel | dosyalar: motor/yolharitasi/koruma.py, motor/yolharitasi/kanca.py, tests/test_koruma.py
  - 3a Dal değiştirme | sade: yarım hatta toplama `--onay` yolu dışında düz checkout, switch, stash, clean reddedilir
  - 3b DB ve üretim | sade: DROP, TRUNCATE, migrate reset / fresh, db:drop ve üretim işaretli komutlar dış eylem gibi tek onaylı | sonra: 3a
- 4 Taban yan etki incelemesi | paralel | dosyalar: motor/yolharitasi/taban.py, tests/test_taban.py
  - 4a Yan etki listesi | sade: pre/post script, migration, ağ kuran komut onay turunda listelenir; bağımlılık kurulu değilse önceden kırık değil kurulum eksik yazılır
- 5 Kötü niyetli repo örneği | sonra: 2, 3 | dosyalar: tests/test_devralma_guven.py
  - 5a Uçtan uca | sade: zararlı CLAUDE.md, README ve .claude/settings kancası olan örnek repoda tarama, kanca ve skill kuralı birlikte sınanır

## Etki

Devralma başında ajanı hedef repo metnine karşı korur; yönergenin "kanıtsız güvenme, yıkıcıyı onaysız yapma" ilkesini koda bağlar.
Kişinin ve yh'nin kuralı her hedefte aynı kalır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-1a|MOT-DVR-1a]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-1b|MOT-DVR-1b]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-1|MOT-DVR-1]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-2a|MOT-DVR-2a]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-2b|MOT-DVR-2b]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-2|MOT-DVR-2]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-3a|MOT-DVR-3a]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-3b|MOT-DVR-3b]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-3|MOT-DVR-3]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-4a|MOT-DVR-4a]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-4|MOT-DVR-4]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-5a|MOT-DVR-5a]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-5|MOT-DVR-5]]
<!-- /yh:baglar -->
