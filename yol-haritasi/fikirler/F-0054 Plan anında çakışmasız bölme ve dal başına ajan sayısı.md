---
tur: fikir
id: F-0054
durum: yerlesti
kaynak: kisi
tarih: 2026-12-02
boyut: L
merdiven: 3
dogrulandi: evet
maddeler: mot-bas-110, mot-bas-110a, mot-bas-110b, mot-bas-111, mot-bas-111a, mot-bas-111b, mot-bas-112, mot-bas-112a, mot-bas-112b, mot-bas-113, mot-bas-113a, mot-bas-113b, mot-bas-110c
ilerleme: 13/13
uygulandi: 2026-12-02
---
# F-0054 Plan anında çakışmasız bölme ve dal başına ajan sayısı

## Amaç

Yol haritası baştan kurulurken ve fikir yerleşirken maddeler dosya listesiyle gelir; dallar otomatik koşu en çok ajanı kullanabilsin diye çakışmasız bölünür; onaydan önce dal başına beklenen ajan sayısı, hızlanma ve darboğaz görünür

## Kabul

- Hat `maddeler` aşaması: dosya listesi olmayan yaprak varken onay sorusu açılmaz; eksikler ve tahmin listelenir.
- Simülasyon: ayrık dosyalı 9 maddelik örnek dalda beklenen ajan sayısı 3, hızlanma ≥ 2,5; ortak dosyalı örnekte düşer, sıcak
  dosya ve toplama önerisi çıkar; bağımlılık zinciri doğru zamanlanır.
- Fikir taslağındaki `| dosyalar: a, b` yerleşen maddeye `dosyalar::` olarak yazılır.
- Onay sorusu (hat) ve yerleştirme çıktısı (fikir) dal başına ajan sayısını ve hızlanmayı taşır; eşik altında uyarır,
  engellemez (K-0220).
- Plan isabeti (gerçek dosyaların planda yazılı oranı) ölçülür ve raporlanır.

## Boyut gerekçesi

L: iki giriş yolu (başlangıç hattı, fikir yerleştirme), simülasyon modülü + komut, onay metni, ortak dosya önerisi, isabet
ölçümü, belge; 8 yaprak, çoğu S / M. Koşu tarafı (otomatik ajan sayısı) ayrı fikir: F-0053 (K-0223).

## İç tarama

- Çakışma kuralı hazır: `sahiplik.cakisma(paralel=True)`, `ortak_dosyalar` (`[paralel] ortak`), `paralel_hayir`.
- Kuru dalga hazır (`paralel_plan.hesapla`): yalnız şu an hazır işlere bakar, bağımlılık zincirini ve bitmemiş planı zamanlamaz.
- `dosya_tahmin.ipucu` eksik listeye tahmin söyler; `_durum/dosya_gercek.json` (68b) biten işin gerçek dosyaları.
- `hat.maddeler_sor` dal ağacını tek soruda sorar, `imza::` yazar; dosya listesi denetimi yok.
- `fikir.taslak_oku` yalnız `| sade:` okur; `| dosyalar:` yok. `yerlestir` bugün yalnız `dosya_ipucu` döner (68b).
- Hat aşama sırası: `planlar` → … → `maddeler` → `duzen`; klasör iskeleti maddelerden sonra gelir, dosya listesi onaylı
  `planlar/mimari.md` `Yapı` bölümünden yazılır.
- Ölçüm: kuru dalga N=3 ortalama 1,38; hazır 18 işin 10'u dosya bilgisiz. `dosya_gercek.json` 49 madde: rastgele üçlülerin
  %92'si çakışmasız, en sıcak 4 dosya hariç %98 (küçük örnek). Darboğaz plan anında dosya bilgisinin yokluğu.
- F-0052 geriye dönük ölçüm: sıcak dosyalar `cli.py` 71, `kos.py` 67, `TASARIM.md` 50 madde; ortak dosya kalıbı gerekli.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| automazeio/ccpm | 8481 | 2026-11-04 | MIT | Shell | 2 | ilham | liste kaynağı: serbest (gh arama); `parallel` / `conflicts_with` alanı, akış başına dosya kalıbı, "Coordination Points"; istemle, denetim yok |
| twisted/towncrier | 935 | 2026-11-16 | MIT | Python | 1 | ilham | liste kaynağı: serbest; CHANGELOG parça dosyası kalıbı; yalnız Python, kurulmaz (K-0221) |
| eyaltoledano/claude-task-master | 28592 | 2026-12-02 | NOASSERTION | JavaScript | 1 | reddet | liste kaynağı: serbest; MIT + Commons Clause; bağımlılık ve karmaşıklık var, dosya / paralel bölme yok |
| max-sixty/worktrunk | 12890 | 2026-12-02 | Apache-2.0 | Rust | 0 | reddet | liste kaynağı: serbest (gh arama "parallel agents worktree"); iş ağacı yönetimi, bizde `is_agaci.py` |
| generalaction/emdash | 6335 | 2026-12-02 | Apache-2.0 | TypeScript | 0 | reddet | liste kaynağı: serbest; paralel ajan masaüstü uygulaması, iş bölmez |
| smtg-ai/claude-squad | 8913 | 2026-11-13 | AGPL-3.0 | Go | 0 | reddet | liste kaynağı: serbest; oturum yöneticisi, iş bölmez |

## Sorgular

- iç: `yh sor benzer` (3 alt ajan çakışmasız bölme, paralel ajan çakışma dosya, ikinci ajan aynı dosya, üç ajan, çakışma, dosya kilidi)
- iç: TASARIM §25 (maddeler aşaması), §21 (fikir taslağı); `hat.py`, `fikir.py`, `paralel_plan.py`, `sahiplik.py`, `dosya_tahmin.py`
- iç: kuru dalga ölçümü ve `dosya_gercek.json` üçlü çakışma ölçümü
- dış: gh arama "parallel agents worktree", "agent orchestrator worktree claude", "changelog fragments"; depo README (ccpm
  `references/execute.md`, `conventions.md`)
- karar: K-0213, K-0218; bu fikrin cevapları K-0219, K-0220, K-0221, K-0222

## Seçilen yol

Kendimiz, ccpm ve towncrier ilhamıyla. Plan anında her yaprak `dosyalar::` taşır (hat: kapı; fikir: taslak satırı). Motor
planı liste zamanlamayla benzetir: bağımlılığı biten işler plan sırasıyla tavan kadar yuvaya girer, çalışan işle çakışan
(`sahiplik.cakisma`) girmez; ağırlık 1 (`efor:: opus-high` 2). Çıktı dal başına beklenen ajan sayısı, hızlanma (toplam ağırlık /
bitiş zamanı), sıcak dosya ve bağımlılık darboğazı. Şerit maddeye yazılmaz (bayatlar), her seferinde hesaplanır. Eşik
`[paralel] esik_hiz` (varsayılan 0,67 × tavan) altında onay sorusu uyarı + yeniden bölme önerisi taşır, onay kişide.
Çok maddenin dokunduğu dosya için dal sonuna toplama maddesi önerilir; mimari plan şablonuna kayıt / parça dosyası kalıbı.

## Neden hazırı değil

ccpm aynı fikri istemle yapıyor (akış başına dosya kalıbı) ama sonucu denetlemiyor; harita, `dosyalar::`, çakışma kuralı ve
kanıt onda yok. towncrier yalnız CHANGELOG ve yalnız Python. Öteki araçlar ajan çalıştırır, iş bölmez. Yazılan: var olan
çakışma kuralı üstünde plan anı simülasyonu, kapı ve öneri.

## Lisans

Yeni bağımlılık yok; standart kitaplık. ccpm (MIT) ve towncrier (MIT) yalnız fikir kaynağı; kod alınmaz.

## Yapı taslağı

alan: MOT-BAS

- 1 Plan anında dosya listesi
  - 1a Fikir taslağında dosya listesi: taslak satırı dosyalar alır, yerleşen maddeye dosyalar alanı yazılır | sade: Fikirden açılan her işin hangi dosyalara dokunacağı plan yazılırken belirlenir.
  - 1b Maddeler aşamasında dosya kapısı: listesiz yaprak varken onay sorusu açılmaz, eksikler ve tahmin söylenir | sade: Yeni projenin planı, her işin dosyaları yazılmadan onaya gitmez.
- 2 Dal başına ajan sayısı
  - 2a Şerit simülasyonu: tavan, bağımlılık ve ortak dosya kısıtıyla zamanlama; dal başına ajan sayısı, hızlanma, darboğaz | sade: Plan onaylanmadan her dalda kaç ajanın aynı anda çalışabileceği hesaplanır.
  - 2b Komut: kuru dalgaya plan kipi, dal ya da fikir için simülasyon | sade: Planın kaç ajanla yürüyebileceği tek komutla görülür.
- 3 Onay ve ortak dosya
  - 3a Onaya dal genişliği: hat onay sorusu ve fikir yerleştirme çıktısı ajan sayısını söyler; eşik altında yeniden bölme önerisi | sade: Kişi planı onaylarken her dalın kaç ajanla yürüyeceğini görür; az çıkarsa önce daha iyi bölme önerilir.
  - 3b Toplama maddesi: çok maddenin dokunduğu dosya için dal sonuna toplama önerisi; mimari plana kayıt ve parça dosyası kalıbı | sade: Herkesin dokunduğu dosyalar tek bir toplama işine kalır, öteki işler birbirini beklemez.
- 4 Ölçüm ve belge
  - 4a Plan isabeti: planda yazılan dosyalar ile gerçek commit dosyaları kıyası, düşükse ders | sade: Planda yazılan dosyaların gerçekte ne kadar tuttuğu ölçülür.
  - 4b Belge: tasarım belgesinde maddeler aşaması ve fikir taslağı biçimi, fikir ve hat başvuru notları | sade: Çakışmasız planlamanın nasıl çalıştığı belgelere yazılır.

## Etki

- Değişen modüller: `fikir` (taslak + yerleştirme özeti), `hat` (maddeler kapısı + onay metni), `paralel_plan` ya da yeni
  `serit` (simülasyon), `cli` (`yh kos plan --simule`), `sablonlar/yazilim/sablon.toml` (mimari `Yapı` kalıp ipucu).
- Belgeler: TASARIM §21, §25; `skills/yh/reference/fikir.md`; hat başvuru notu.
- Ayar: `[paralel] esik_hiz` (isteğe bağlı); tavan F-0053 ile ortak (`[kos] paralel_tavan`).
- Bağlı fikir: F-0053 koşuda ajan sayısını otomatik seçer; bu fikir onun isabetini artırır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Başlangıç hattı 14 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-110a|MOT-BAS-110a]], [[Başlangıç hattı 14 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-110b|MOT-BAS-110b]], [[Başlangıç hattı 14 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-110c|MOT-BAS-110c]], [[Başlangıç hattı 14 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-110|MOT-BAS-110]], [[Başlangıç hattı 14 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-111a|MOT-BAS-111a]], [[Başlangıç hattı 14 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-111b|MOT-BAS-111b]], [[Başlangıç hattı 14 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-111|MOT-BAS-111]], [[Başlangıç hattı 14 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-112a|MOT-BAS-112a]], [[Başlangıç hattı 14 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-112b|MOT-BAS-112b]], [[Başlangıç hattı 14 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-112|MOT-BAS-112]], [[Başlangıç hattı 14 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-113a|MOT-BAS-113a]], [[Başlangıç hattı 14 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-113b|MOT-BAS-113b]], [[Başlangıç hattı 14 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-113|MOT-BAS-113]]
<!-- /yh:baglar -->

## Denetim (2026-12-02)

- Dosyaları ayrı iki iş bağımsız değildir: yerleştirme sıra yazmıyordu, paralel koşuda sıralı işler aynı anda başlardı.
  Çözüm MOT-BAS-110c: taslakta `| sonra:` ve `| paralel`; alt maddeler varsayılan sıralı, paralellik dallardan (şerit).
  Bu fikrin ve F-0053'ün maddelerine sıra elle yazıldı.
- `yh faz uygula` da baştan plan kurar: 110b kapısına alındı.
- Simülasyon her işi eşit sayıyordu: 111a ağırlığı geçmiş süreden alır.
- Toplama maddesi kullanılınca öteki işlerin kabulü modül düzeyinde yazılır (112b).

