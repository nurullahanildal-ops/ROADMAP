# Tetik ölçümü

Kaynak: F-0050, YAY-HER-16a. Soru: yh skill'i ile `/yh-fikir` ve `/yh-kos` komutlarının açıklamaları doğru istekte devreye giriyor,
yanlış istekte susuyor mu? Gerçek Claude ile ölçülür. Model ya da açıklama değişince aynı küme yeniden koşulur.

## Küme

| dosya | tetiklemeli | tetiklememeli | ölçülen açıklama |
|---|---|---|---|
| `tests/e2e/tetik/yh.json` | 12 | 10 | `skills/yh/SKILL.md` |
| `tests/e2e/tetik/yh-fikir.json` | 10 | 10 | `commands/yh-fikir.md` |
| `tests/e2e/tetik/yh-kos.json` | 10 | 10 | `commands/yh-kos.md` |

- Biçim skill-creator'ınki: `[{"query": "…", "should_trigger": true}]`. İstekler Türkçe.
- Tetiklememeliler yakın ıskalar: aynı sözcük başka iş (yol haritası sunumu, haritada yol tarifi, sabah koşusu, isim fikri,
  "ekleyelim" diye kod değişikliği), komşu araç (Jira, Obsidian Dataview, Görev Zamanlayıcı, GitHub Actions, Docker) ve kardeş
  komutun işi (`yh-fikir` kümesinde "sıradaki iş", `yh-kos` kümesinde "nerede kaldık", "yeni fikir").
- Biçim denetimi Claude çağırmaz: `py -3.12 -m unittest tests.test_tetik_eval` (en az 10 + 10, yinelenmesiz, çoğu Türkçe, açıklama
  kaynağı var).

## Nasıl koşulur

Yalnız kişi koşar: ağ ve jeton harcar. Tam koşu (22 + 20 + 20) × 3 = 186 kısa `claude -p` çağrısı + 1 ön sınama.

```
py -3.12 tests/e2e/tetik_olc.py                          # üç küme, istek başına 3 tekrar
py -3.12 tests/e2e/tetik_olc.py --skill yh --tekrar 1    # ucuz deneme: 22 çağrı
py -3.12 tests/e2e/tetik_olc.py --model <model kimliği>  # belli modelle (boş = kişinin varsayılanı)
py -3.12 tests/e2e/tetik_olc.py --dongu 3 --model <…>    # açıklama döngüsü: çok daha pahalı, öneri üretir
py -3.12 tests/e2e/tetik_olc.py --kume-denetle           # yalnız kümeleri denetle
```

Sonuç bu dosyada aşağıdaki işaretlerin arasına yazılır; önceki ölçüm git geçmişinde kalır. `--json <yol>` ham sonucu da yazar.

## Yöntem

- skill-creator resmi eklentisi (K-0208) olduğu gibi kullanılır, kodu depoya kopyalanmaz (Apache-2.0). `run_eval` her istekte geçici
  projenin `.claude/commands/` klasörüne ölçülen açıklamayla bir komut koyar, `claude -p` akışında Claude'un ilk aracı bu komutu
  (Skill ya da Read ile) açıyor mu bakar. Geçme: tetiklemeli istekte tetik oranı ≥ 0.5, tetiklememelide < 0.5.
- Sarmalayıcı (`tests/e2e/tetik_olc.py`) yalnız uyum ekler: skill-creator pipe beklerken `select` kullanır, Windows'ta çalışmaz;
  yerine Windows'ta çalışan bekleme konur. Süreç havuzu yerine iş parçacığı havuzu, Türkçe açıklama bozulmasın diye UTF-8 kipi.
- Yalıtım: `claude -p` `--setting-sources project --strict-mcp-config` ile, geçici boş projede koşar. yh kullanıcı düzeyinde kuruluysa
  yalıtımsız ölçümde sahte komut gerçek yh ile yarışır; kişisel hook'lar istemi değiştirir. Ön sınama yüklü adlarda `yh` / `yh-…`
  görürse ya da oturum açılmazsa ölçüm başlamaz (sayısız rapor yazılmaz).

## Bilinen sınırlar

- Her açıklama tek başına ölçülür. yh, yh-fikir, yh-kos birlikte kuruluyken hangisinin seçildiği ölçülmez (YAY-HER-16b).
- Claude ilk araç olarak başka bir şey çağırırsa (ör. `.yolharitasi.toml` var mı diye bakmak) skill-creator bunu "tetiklenmedi" sayar.
- Kısa, tek adımlı istekler hiçbir skill'i tetiklemeyebilir (skill-creator notu); kümedeki istekler bu yüzden işi tarif edecek uzunlukta.
- `--setting-sources project` ile kişisel oturumun açılıp açılmadığı henüz denenmedi; ön sınama ilk çağrıda yakalar.

## Açıklama değişikliği

`--dongu` önerisi aşağıdaki öneri bölümüne yazılır. `skills/yh/SKILL.md` ve komut dosyaları kişi onaylamadan değişmez (F-0050 kabul).

<!-- tetik:olcum -->
## Son ölçüm: henüz koşulmadı

- 2026-12-04: kümeler, sarmalayıcı ve birim testi hazır. Ölçümü koşu ajanı yapamadı: alt ajanın `claude -p` çağrısı izin denetimine
  takıldı (ağ + yeni Claude oturumu; alt ajan sözleşmesi ikisini de yasaklar). Sayı yok, uydurulmadı.
<!-- /tetik:olcum -->
