---
tur: fikir
id: F-0020
durum: yerlesti
kaynak: kisi
tarih: 2026-11-28
boyut: L
merdiven: 5
dogrulandi: evet
maddeler: ekl-kur-6, ekl-kur-6a, ekl-kur-6b, ekl-kur-6c, ekl-kur-6d, ekl-kur-6e, ekl-kur-6f
ilerleme: 7/7
uygulandi: 2026-11-29
---
# F-0020 Araç denetimi: projede gereksiz skill / kanca / MCP / eklentiyi ölç, kapatmayı ve gerekeni eklemeyi öner

## Amaç

Token tasarrufu: proje amacına ve yapısına uymayan skill, kanca, MCP ve eklenti her oturumda bağlam yemesin; gerekenler eksik kalmasın; kapatma ve ekleme kişi izniyle

## Kabul

- `yh arac` salt okuma envanter: skill (proje / kullanıcı / eklenti), komut, kanca, MCP, eklenti; her birine son 30 gün çağrı sayısı ve eklenen bayt (token tahmini, "tahmin" etiketli) (test).
- Öneri proje amacına (`amac` kararı) ve yapıya (dil, altyapı) göre: kapat / koru / ekle; belirsiz = koru (test).
- Kapatma ve ekleme tek soru turunda kişiye sorulur; onayla yalnız projenin `.claude/settings.json`'una yazılır, önce yedek, geri alma satırı (test).
- Kullanıcı düzeyi (`~/.claude`) için yalnız öneri metni; hiçbir zaman yazılmaz (K-0108).
- Yarım zincirde sorgudan sonra adım (MOT-BAS-26e); yeni projede hattın skill aşaması araç aşamasına genişler.
- Standart kitaplık, ağ yok (ekleme önerisinde `npx skills find` yalnız `[arastirma] ag` izinliyse); testler, ruff, mypy temiz.

## Boyut gerekçesi

L: envanter + ölçüm + uygunluk + ekleme önerisi + yazım / geri alma + iki hatta bağlantı; Claude Code ayar biçimleri (settings.json, `.mcp.json`, `~/.claude.json`, eklenti `hooks.json`) ayrı ayrı okunur.

## İç tarama

- `yh sor benzer`: benzer kayıt yok.
- `yh hat skill` (hat.md "skill: ön skill kontrolü"): kurulu SKILL.md taraması + aday; ölçüm ve kapatma yok.
- `yh saglik --cift`: CLAUDE.md ↔ skill çift kural; `saglik.ctx_yamasi`: bağlam eklentisi yaması.
- `kos.py` ölçüm (1061 çevresi): Claude Code olay / oturum kaydından araç çağrısı ve girdi token'ı; yeniden kullanılır.
- Oturum kaydında `attachment.type = hook_success` (hookName, command, stdout) ve `hook_additional_context` satırları var: kanca başına eklenen bayt ölçülebilir. `mcp__<sunucu>__<araç>` çağrıları sunucu başına sayılabilir; `deferred_tools_record` ertelenmiş araçları listeler.
- Bu oturumda örnek: kullanıcı düzeyindeki bir kanca yh isteğine ilgisiz bir projenin notlarını ekledi; bağlam eklentisi alt ajan istemine yaklaşık 3 KB ekledi.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| mstuart/mcp-prune | ? | ? | MIT | ? | 2 | ilham | kayıtta çağrısı sıfır olan MCP sunucusu "kullanılmıyor" |
| affaan-m/everything-claude-code | ? | ? | MIT | ? | 2 | ilham | context-budget skill'i: araç şeması başına ~500 token tahmini, 5'ten çok MCP uyarısı |
| rohitg00/pro-workflow | ? | ? | ? | ? | 1 | ilham | mcp-audit: bugün kullanılmayan yarın gerekebilir, göreve göre değerlendir |
| belchman/claude-skills | ? | ? | MIT | ? | 1 | ilham | audit-claude-overhead: adını söylemeden ve sormadan hiçbir şeyi kapatma |
| melodic-software/claude-code-plugins | ? | ? | MIT | ? | 1 | ilham | context-audit skill'i |

Ek: PyPI `unclog` (skill, komut, MCP token maliyeti; 30 günlük çağrı sayısı; oturum kaydı artık araç şeması yazmıyor, kesin token bilinmez). Yıldız / tarih / lisans `yh fikir dogrula` ile doğrulanır.

## Sorgular

- Claude Code audit unused MCP servers skills plugins context token usage tool
- Claude Code settings.json enabledPlugins per project disable MCP server disabledMcpjsonServers

## Seçilen yol

Kendimiz, en küçük yapı: yerel oturum kayıtlarından ölçüm (standart kitaplık), proje amacı ve yapısıyla eşleştirme, tek soru turu, yalnız proje ayarına onaylı yazım. Kapatma: proje `.claude/settings.json` `enabledPlugins: {"<ad>": false}` ve `disabledMcpjsonServers`. Yerleşik MCP sunucuları ayarla kapatılamıyor (açık Claude Code sorunu): "kapatılamaz" yazılır. Proje düzeyi MCP anahtarlarının okunduğu yer sürüme göre değişmiş; uygulamada `/mcp` ile doğrulanır.

## Neden hazırı değil

Hazırlar npm / PyPI kurulumu ister; depo kuralı yalnız standart kitaplık ve kurulumsuz. Gereken veri zaten yerel kayıtta; yh'nin amaç kararı ve yarım zinciriyle bağlanması da hazırlarda yok.

## Lisans

Kod alınmaz, yalnız fikir (ilham). Yeni bağımlılık yok.

## Yapı taslağı

alan: EKL-KUR

- 1 Araç envanteri: proje, kullanıcı ve eklenti skill / komut / kanca / MCP / eklenti listesi, salt okuma (yh arac)
  - 1a Ölçüm: son 30 gün oturum kaydından kanca başına bayt, MCP sunucusu başına çağrı, skill çağrısı; token tahmini (test)
  - 1b Uygunluk: amaç kararı ve proje yapısıyla eşleştirme; kullanılmayan ve uzak = kapat adayı, belirsiz = koru (test)
  - 1c Ekleme önerisi: yh hat skill adayları ve yapıya uygun skill / MCP; ağ izinliyse arama; kurulum kişiye (test)
  - 1d Uygula: tek soru turu, onayla proje .claude/settings.json'a yazar, yedek ve geri alma; kullanıcı düzeyi yalnız öneri (test)
  - 1e Bağlantı: yarım zincirde sorgudan sonra, yeni projede skill aşaması araç aşamasına genişler, saglik hatırlatır (test)
  - 1f Uçtan uca: örnek kasada sahte kayıtlarla ölçüm, öneri, yazım ve geri alma (test)

## Etki

Her oturumda gereksiz bağlam düşer (kanca metni, MCP şemaları, ilgisiz skill açıklamaları); yarım ve yeni projede gereken araç baştan önerilir. Kişi neyin ne kadar yediğini sayıyla görür.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-6a|EKL-KUR-6a]], [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-6b|EKL-KUR-6b]], [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-6c|EKL-KUR-6c]], [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-6d|EKL-KUR-6d]], [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-6e|EKL-KUR-6e]], [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-6f|EKL-KUR-6f]], [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-6|EKL-KUR-6]]
<!-- /yh:baglar -->
