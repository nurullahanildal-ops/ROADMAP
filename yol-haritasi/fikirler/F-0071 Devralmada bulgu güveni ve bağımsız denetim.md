---
tur: fikir
id: F-0071
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
boyut: L
merdiven: 5
dogrulandi: evet
maddeler: mot-dvr-14, mot-dvr-14a, mot-dvr-15, mot-dvr-15a, mot-dvr-15b, mot-dvr-16, mot-dvr-16a, mot-dvr-17, mot-dvr-17a, mot-dvr-18, mot-dvr-18a, mot-dvr-19, mot-dvr-19a
ilerleme: 13/13
uygulandi: 2026-12-07
---
# F-0071 Devralmada bulgu güveni ve bağımsız denetim

## Amaç

Kanıtı zayıf bulgu iş açmaz, ölü kod yanlışlıkla silinmez, analiz ajanı yazamaz, büyük iş ikinci gözden geçer

## Kabul

- Sorgu bulgusunda `guven` 0–100; 80 altı sorun açmaz, belirsiz listesine gider.
- Adı başka yerde metin olarak geçen ölü kod kalemi `arsivle_sil` değil `sor` önerisi alır; TODO hasadı HACK'i de bulur.
- Modül düzeyi A→B→C→A döngüsü bulgu olur.
- Denetçi ajanın araçları Read, Grep, Glob; Edit / Write / Bash yok.
- Testsiz modüle dokunan düzeltme maddesinden önce davranış testi alt maddesi açılır.
- L / XL madde kapanmadan denetçi diff'i gözden geçirir; güven ≥ 80 bulgu varsa madde kapanmaz, sorun açılır.
- Tam takım + ruff + mypy temiz.

## Boyut gerekçesi

L: altı dal; yeni ajan tanımı, kurulum kopyası ve koşu kapanışına yeni adım.

## İç tarama

Yönergenin §6 (ölü kod), §7 (test eksikliği) ve §11 (ajan organizasyonu) bölümleri kodla karşılaştırıldı (2026-12-05, salt okuma).

- `sorgu_paket.py:140-141`: bulgu alanları mercek, önem, özet, kanıt, öneri; güven yok. Kanıtsız bulgu düşüyor (`sorgu_paket.py:211`).
- `toplama_olu.py:43,60,78`: vulture yüzdesi alınıyor, knip sabit 100; `toplama_oneri.py:95` her kalem `arsivle_sil`.
- Dinamik kullanım (getattr, entry_points, `__all__`, route, manifest, eklenti kaydı) denetimi yok.
- `yarim.py:31`, `kesif.py:320`: TODO, FIXME, XXX var; HACK yok.
- `mimari.py:84`: yalnız dallar arası A↔B; modül düzeyi uzun döngü yok. Tarjan `harita.py:227-276` maddeler için var.
- `.claude/agents/yh-isci.md`: tek ajan, Edit / Write her zaman açık; analizde salt okuma yalnız istem metni (`sorgu_paket.py:139`).
- Karakterizasyon testi kuralı yok; `toplama_uygula.py:559` yalnız test komutu yoksa reddediyor.
- Bağımsız kod gözden geçirme yok; F-0038 yalnız karar kartlarını gözden geçiriyor (`sorgu_taze.py:1-6`). Bitti kapısı mekanik (`kanit.py:72,147`).
- Var ve yeterli: silmede `--onay` + arşiv + bundle + test kırmızıysa geri alma (`toplama_uygula.py:547-559`); paralel yazma sınırı ve kilit (`paralel_sinir.py`, `kanca.py:498-545`).
- Yakın biten madde: MOT-BAS-31c (ölü kod aracı). Bu kart aracın çıktısını güvene bağlar.

## Dış tarama

Liste kaynağı: serbest (kişinin yönergesinde adı geçen depolar). Kod indirilmedi.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| anthropics/claude-plugins-official | ? | ? | ? | Markdown | 3 | ilham | feature-dev code-reviewer yalnız güven ≥ 80 bulguyu yazar; ajanlarda Edit / Write yok. liste kaynağı: serbest |
| obra/superpowers | ? | ? | ? | Shell | 2 | ilham | alt görev başına ayrı gözden geçirme; tamamlamadan önce doğrulama. liste kaynağı: serbest |
| webpro-nl/knip | ? | ? | ISC | TypeScript | 2 | kullan | zaten kodda (K-0131); çıktısı güvene bağlanır, araç değişmez. liste kaynağı: serbest |
| jendrikseipp/vulture | ? | ? | MIT | Python | 2 | kullan | zaten kodda; `--min-confidence` yüzdesi güven alanına taşınır. liste kaynağı: serbest |
| ast-grep/ast-grep | 16.9k | ? | MIT | Rust | 1 | ilham | kuruluysa dinamik iz aramasında yapısal kalıp; kurulmaz. liste kaynağı: serbest |

## Sorgular

- code reviewer confidence threshold agent findings
- subagent driven development review each task
- dead code false positives dynamic import reflection entry points

## Seçilen yol

Kendimiz yazarız: bulgu sözleşmesine güven alanı, ölü kodda metin izi denetimi, `harita.py` Tarjan'ının modül ağına uygulanması, araçsız
denetçi ajan tanımı, yenisira'da davranış testi alt maddesi, koşu kapanışında L / XL için denetim adımı. knip ve vulture olduğu gibi kalır.

## Neden hazırı değil

feature-dev ve superpowers bir istem / skill kümesi; yh'nin kanıt kapısına (`yh bitti`) ve harita maddelerine bağlanamaz. İlkeleri alınır,
uygulama motorun kendi sözleşmesinde olur.

## Lisans

knip (ISC) ve vulture (MIT) zaten kullanılıyor; yeni kod alınmadı.

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · ek: `| sade: …` `| dosyalar: a.py, b/` `| sonra: 1a` `| paralel` (alt maddeler varsayılan sıralı; dallar şerittir) -->

alan: MOT-DVR

- 1 Güven alanı | dosyalar: motor/yolharitasi/sorgu_paket.py, motor/yolharitasi/bulgular.py, tests/test_sorgu_paket.py
  - 1a Sözleşme | sade: bulgu JSON'una guven 0–100; 80 altı sorun açmaz, belirsiz listesine gider
- 2 Ölü kod güvenli tarafta | paralel | dosyalar: motor/yolharitasi/toplama_olu.py, motor/yolharitasi/toplama_oneri.py, motor/yolharitasi/yarim.py, tests/test_toplama_olu.py
  - 2a Dinamik iz | sade: ad başka yerde metin olarak geçiyor mu (getattr, entry_points, __all__, route, manifest, şablon, eklenti kaydı); geçerse güven düşer
  - 2b Güvene göre öneri | sade: yüksek güven ve izsiz kalem arşivle_sil, öteki sor; TODO hasadına HACK eklenir | sonra: 2a
- 3 Modül düzeyi döngü | paralel | dosyalar: motor/yolharitasi/mimari.py, tests/test_mimari.py
  - 3a Tarjan | sade: harita.py Tarjan'ı modül içe aktarma ağına uygulanır; A→B→C→A bulgusu
- 4 Salt okuma denetçi ajan | sonra: 1 | dosyalar: .claude/agents/yh-denetci.md, kur_kullanici.py, motor/yolharitasi/sorgu_paket.py, tests/test_kur_kullanici.py
  - 4a Ajan | sade: araçlar Read, Grep, Glob; sorgu paketi bu ajanı adıyla ister; kur_kullanici kopyalar, var olan dosyaya dokunmaz
- 5 Karakterizasyon testi kuralı | dosyalar: motor/yolharitasi/yenisira.py, skills/yh/reference/kos.md, tests/test_yenisira.py
  - 5a Davranış testi önce | sade: testsiz modüle dokunan düzeltme maddesine önce davranış testi alt maddesi eklenir (dependsOn)
- 6 Büyük işte bağımsız gözden geçirme | sonra: 4 | dosyalar: motor/yolharitasi/kos.py, motor/yolharitasi/islem.py, tests/test_kos_denetim.py
  - 6a Kapanış denetimi | sade: L / XL madde yh bitti öncesi diff'i denetçiye verir; güven ≥ 80 bulgu varsa kapanmaz, sorun açılır

## Etki

"Kanıt olmadan sorun tanımlama" ve "mevcut davranışı anlamadan kod silme" ilkelerini kod kapısına bağlar; analiz ajanı yazamaz, büyük iş
ikinci gözden geçer.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-14a|MOT-DVR-14a]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-14|MOT-DVR-14]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-15a|MOT-DVR-15a]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-15b|MOT-DVR-15b]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-15|MOT-DVR-15]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-16a|MOT-DVR-16a]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-16|MOT-DVR-16]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-17a|MOT-DVR-17a]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-17|MOT-DVR-17]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-18a|MOT-DVR-18a]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-18|MOT-DVR-18]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-19a|MOT-DVR-19a]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-19|MOT-DVR-19]]
<!-- /yh:baglar -->
