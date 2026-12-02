---
tur: fikir
id: F-0037
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: L
merdiven: 3
dogrulandi: evet
maddeler: mot-bas-71, mot-bas-71a, mot-bas-71b, mot-bas-71c, mot-bas-71d, mot-bas-71e
ilerleme: 6/6
uygulandi: 2026-12-02
---
# F-0037 Araç denetimi v2: proje analizine göre gerekli ve gereksiz araç

## Amaç

Proje yapısından araç ihtiyacını çıkar; gerekeni ekle, gereksiz ve kullanılmayanı kapat öner; kişi onayıyla

## Kabul

- `arac_sinyal.py` saf veri: dosya / bağımlılık sinyali → (tür, ad, neden); kanca (biçimlendirici, linter, tür denetimi, ilgili test,
  `.env` ve kilit dosyası koruması), MCP, LSP eklentisi (dil başına), alt ajan, skill. Kategori başına en çok 2; kurulu olan önerilmez (test).
- Envanter genişler: proje kancaları (`.claude/settings.json` `hooks`), proje skill'leri, proje ajanları; kullanıcı düzeyi salt okunur,
  yalnız öneri (K-0108) (test).
- Karar kuralı (K-0194): analizde gerekli çıkan araç kullanılmasa da korunur; gerekli değil ve kullanılmıyorsa kapat önerisi; belirsiz = koru (test).
- Kullanım takvim günüyle değil projenin kendi oturum kayıtlarıyla sayılır (yarım projede uzun ara yanlış "kapat" doğurmaz); kayıt
  yoksa "ölçülemedi", kapat önerilmez (test). `kos.py` ölçüm kodu yeniden kullanılır.
- Çıktı: proje profili (dil, altyapı, test, CI) + kategori başına ekle / koru / kapat + neden + nereye yazılır; tek onay turu.
- Yarım zincir MOT-BAS-26e ve yeni projede skill aşaması (`hat.py` `arac.tara`) aynı yolu kullanır; hat.md ve TASARIM ilgili § güncel.
- Standart kitaplık, ağ yok; unittest, ruff, mypy temiz.

## Boyut gerekçesi

L: sinyal tablosu + üç yeni envanter türü + oturum kaydından proje başına sayım + karar kuralı + iki hatta bağlama ve uçtan uca test.

## İç tarama

- F-0020 (EKL-KUR-6…6f, 7/7): `motor/yolharitasi/arac.py`, `arac_uygula.py`. Ekleme kuralı tek (`EKLE`: web → playwright);
  "kapat" ölçütü yalnız "proje yazısında anılmıyor"; kanca, skill, ajan envantere girmiyor; F-0020 kabulündeki kullanım ölçümü yapılmamış.
- Onay ve yazım hazır: `onaytur.ertele`, `arac_uygula.uygula` (yedek, geri alma, kullanıcı düzeyi yalnız öneri).
- `yh sor benzer`: aynı iş yok (yalnız EKL-KUR-6e bağlantı maddesi).

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| anthropics/claude-plugins-official | ? | ? | Apache-2.0 | Markdown | 3 | uyarla | `claude-code-setup` eklentisi, `claude-automation-recommender` skill'i: sinyal → öneri tabloları (kanca, MCP, LSP, alt ajan, skill), kategori başına 1–2, ilgisiz kategori atlanır; salt okunur; mevcut kurulumu denetlemez, kaldırma önermez |
| mstuart/mcp-prune | ? | ? | MIT | ? | 2 | ilham | kayıtta çağrısı sıfır olan MCP sunucusu "kullanılmıyor" |
| affaan-m/everything-claude-code | ? | ? | MIT | ? | 2 | ilham | context-budget: araç şeması başına token tahmini |
| rohitg00/pro-workflow | ? | ? | ? | ? | 1 | ilham | mcp-audit: bugün kullanılmayan yarın gerekebilir |
| belchman/claude-skills | ? | ? | MIT | ? | 1 | ilham | sormadan hiçbir şeyi kapatma |
| melodic-software/claude-code-plugins | ? | ? | MIT | ? | 1 | ilham | context-audit skill'i |

Liste kaynağı: serbest (kişinin verdiği bağlantı + F-0020 taraması).

## Sorgular

- Claude Code automation recommender hooks MCP skills subagents codebase signals
- Claude Code audit unused MCP servers skills plugins context

## Seçilen yol

Uyarla (K-0197): claude-code-setup tablolarındaki sinyal → öneri eşlemesi kendi dilimizde veri olarak yazılır; kapatma tarafı (bizde
var) proje gerekliliği + proje oturumu kullanımıyla güçlenir.

## Neden hazırı değil

Hazır eklenti yalnız ekleme önerir, serbest metin üretir, yh kararına ve onay turuna bağlanmaz, gereksizi bulmaz.

## Lisans

Apache-2.0; kod alınmaz, yalnız tablo fikri. Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-BAS

- 1 Araç denetimi v2: proje analizine göre gerekli ve gereksiz araç
  - 1a Sinyal tablosu `arac_sinyal.py` (kanca, MCP, LSP, alt ajan, skill; kategori ≤2; kurulu olan atlanır) ve test
  - 1b Envanter: proje kancaları, skill'ler, ajanlar; kullanıcı düzeyi salt okunur öneri ve test
  - 1c Projenin kendi oturum kayıtlarından araç başına kullanım sayımı (takvim sınırı yok, kayıt yoksa ölçülemedi) ve test
  - 1d Karar kuralı: gerekli → koru; gerekli değil ve kullanılmıyor → kapat; belirsiz → koru (K-0194) ve test
  - 1e Çıktı biçimi (profil + kategori), tek onay turu, yarım ve yeni hatta bağlama, hat.md ve TASARIM güncel, uçtan uca test

## Etki

Yeni ve yarım projede gereksiz araç bağlam yemez, gereken kanca / MCP eksik kalmaz; kullanılmayan ama gerekli araç yanlışlıkla kapanmaz.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Başlangıç hattı 10 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-71|MOT-BAS-71]], [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-71a|MOT-BAS-71a]], [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-71b|MOT-BAS-71b]], [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-71c|MOT-BAS-71c]], [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-71d|MOT-BAS-71d]], [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-71e|MOT-BAS-71e]]
<!-- /yh:baglar -->
