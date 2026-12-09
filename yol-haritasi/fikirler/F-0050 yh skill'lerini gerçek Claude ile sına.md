---
tur: fikir
id: F-0050
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: M
merdiven: 2
dogrulandi: evet
maddeler: yay-her-16, yay-her-16a, yay-her-16b
ilerleme: 2/2
uygulandi: 2026-12-09
---
# F-0050 yh skill'lerini gerçek Claude ile sına

## Amaç

yh skill'lerinin doğru istemde tetiklendiği ve durumu doğru değiştirdiği gerçek Claude ile ölçülsün

## Kabul

- yh, yh-fikir, yh-kos açıklamaları için tetik eval kümesi (en az 10 tetiklemeli + 10 tetiklememeli, Türkçe) `tests/e2e/` altında
  JSON; skill-creator eval / açıklama döngüsüyle ölçülür; tetik oranı raporu `docs/` (ölçüm).
- Açıklama değişikliği önerisi kişiye sorulur (genel kural 2026-12-01); onaysız SKILL.md değişmez.
- Uçtan uca durum sınaması betiği (CI dışı, elle): geçici kasa, `claude -p --output-format stream-json`; `yh` çağrıldı mı ve durum
  dosyası beklenenle aynı mı ("nerede kaldık?", "şunu ekleyelim", "sıradaki iş"); jeton raporu.
- Betik ağ ve jeton harcar: yalnız kişi çalıştırır; varsayılan unittest koşusu değişmez.

## Boyut gerekçesi

M: eval kümesi + ölçüm raporu + küçük durum sınaması betiği; motor değişmez.

## İç tarama

- Testler birim düzeyinde; `claude -p` yalnız kos sürücüsünde (`kos.py`); skill tetik sınaması yok.
- `olcum.py` skill çağrısını sayar, tetik doğruluğunu ölçmez.
- skill-creator resmi eklentisi açıldı (K-0208).
- `yh sor benzer`: benzer kayıt yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| anthropics/claude-plugins-official | 48838 | 2026-12-01 | Apache-2.0 | Python / Markdown | 3 | kullan | skill-creator: tetik eval sorguları, açıklama iyileştirme döngüsü, skill'li / skill'siz kıyas |
| shiquda/roadmap-skill | 81 | 2026-03-18 | MIT | TS | 2 | ilham | gerçek Claude Code ile skill çağrıldı mı + saklanan veri raporla aynı mı; Claude girişi korunur, durum yalıtılır |
| gannonh/agent-pm | 31 | 2025-10-27 | MIT | TS | 1 | ilham | MCP bütünleşme sınamaları |
| sysadminanywhere/workrelay | 1 | 2026-11-08 | Apache-2.0 | JS | 1 | ilham | duman sınaması geçici çalışma alanında |
| skogai/skogai-pm | 1 | 2026-08-11 | MPL-2.0 | Markdown / JS | 0 | reddet | sınama betiği yok |

Liste kaynağı: serbest (kişinin verdiği bağlantı; K-0207). Depolar GitHub API ile okundu, indirilmedi.

## Sorgular

- claude code skill trigger evaluation
- end to end skill verification claude print stream json

## Seçilen yol

Kullan: skill-creator eklentisi olduğu gibi (tetik eval + açıklama döngüsü); durum eşleşmesi için küçük betik roadmap-skill yönteminden ilham, kod alınmaz.

## Neden hazırı değil

skill-creator tetik ve çıktı kalitesini ölçer; yh durum dosyasının doğru değiştiğini sınamaz. Bu kısım için küçük betik gerekir.

## Lisans

skill-creator Apache-2.0: eklenti olarak kullanılır, depoya kopyalanmaz. roadmap-skill MIT: yalnız yöntem. Yeni bağımlılık yok.

## Yapı taslağı

alan: YAY-HER

- 1 yh skill'lerini gerçek Claude ile sına | sade: yh komutlarının doğru istekte devreye girdiği ve işi doğru yaptığı gerçek Claude ile denenir.
  - 1a Tetik eval kümesi ve skill-creator ölçümü, rapor | sade: Hangi isteklerde yh'nin devreye girmesi gerektiği listelenir ve ölçülür; sonuç rapora yazılır.
  - 1b Uçtan uca durum sınaması betiği, elle çalışır | sade: Geçici bir projede gerçek Claude'a üç istek verilir ve yh kayıtlarının doğru değiştiği denetlenir.

## Etki

Yayından önce yh'nin gerçekten devreye girdiği kanıtlanır; model değişince aynı küme yeniden ölçülür.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-16a|YAY-HER-16a]], [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-16b|YAY-HER-16b]], [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-16|YAY-HER-16]]
<!-- /yh:baglar -->
