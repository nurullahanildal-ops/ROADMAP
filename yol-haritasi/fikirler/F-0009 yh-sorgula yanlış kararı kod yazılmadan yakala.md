---
tur: fikir
id: F-0009
durum: yerlesti
kaynak: kisi
tarih: 2026-11-27
boyut: L
merdiven: 3
dogrulandi: evet
maddeler: mot-srg-1, mot-srg-1a, mot-srg-1b, mot-srg-1c, mot-srg-1d, mot-srg-1e, mot-srg-1f, mot-srg-1g, mot-srg-1h
ilerleme: 9/9
uygulandi: 2026-11-27
---
# F-0009 yh-sorgula: yanlış kararı kod yazılmadan yakala

## Amaç

Yarım ya da karar aşamasındaki projede ve kurulmuş yol haritasında yanlış kararı, projeyi yanlış yönlendiren markdown'ı ve eksik soruyu kod yazılmadan bulmak; mekaniği düzeltmek, anlamı kişiye sormak, işi haritaya eklemek; yarım projedeki 3 mimari soruyu (MOT-BAS-10) tetiklemek

## Kabul

- `/yh-sorgula` ve `yh sorgula tara|paket|bulgu|uygula|durum` var; tara jeton harcamadan harita, karar, fikir kartı ve CLAUDE.md üzerinde 9 geçiş (A–I) yürütür, her bulgu önem (KRİTİK / YÜKSEK / ORTA / DÜŞÜK) ve kanıt (dosya:satır) taşır, en çok 50 bulgu + taşma özeti, kayıt `_durum/sorgu.json` (test).
- Anlam incelemesi ≤ 4 KB paketle yapılır (amaç, yük taşıyan 8 karar / madde, motor bulguları); mercekler: amaç ↔ karar, ön-ölüm, yük taşıyan varsayım. Kanıtsız bulgu düşer; sıfır bulguda bir kez yeniden bakılır.
- Yarım projede 2d bitince sorgu MOT-BAS-10'un 3 sorusunu (mimari, backend, dosya düzeni) çalıştırır; 2e ondan sonra gelir.
- Düzeltme (K-0042): mekanik bulgu doğrudan yamalanır; anlam değiştiren bulgu süzgeçten tek turda en çok 5 soru olur (Etki × Belirsizlik, önerili seçenek); değişen karar yeni `K-NNNN` + `yerine::`, eskisi `durum: yerine-gecti` (silinmez); gereken iş `bulundu::` madde; büyük mimari değişiklik `kisi:: karar` (test).
- Tetikleme (K-0043): başlangıç hattında `duzen` → `sorgu` → `kapanis`; açık KRİTİK bulgu kod kapısını ve `yh kos sonraki`'yi tutar; kod başladıktan sonra karar / madde eşiği ya da kilometre bitince oturum açılışında öneri (test).
- Skill sorgu niyetini algılar ("sorgula", "emin miyiz", "doğru mu gidiyoruz") ve `/yh-sorgula` önerir (test).
- Uçtan uca: yanlış karar ekili örnek harita → bulgu → soru → yerine geçen karar → madde (test_uctan_uca); bu depoda bir kuru koşu kişiye raporlanır.

## Boyut gerekçesi

L: 8 alt madde; yeni modül `motor/yolharitasi/sorgu.py` + `hat.py`, `kanca.py`, `kos.py`, `beyin.py`, `cli.py`, şablon aşama listesi, komut ve reference dosyası, TASARIM §27. Var olan işlevler yeniden kullanılır (`suzgec`, `beyin.benzer`, `yarim.koddan_kararlar`, `saglik.cift_kural`, `saglik.kaynak_kaymasi`, `dogrula`). Yeni bağımlılık yok.

## İç tarama

- `yh sor benzer`: yalnız MOT-BAS-10 (F-0006, yarım projede 3 mimari soru) yakın. Tetikleyicisi yok: yalnız MOT-BAS-2d'ye bağlı, skill ne zaman çalıştıracağını bilmiyor. Bu fikir onu tetikler; yinelenmez.
- `yh dogrula` biçim, kimlik, döngü; `yh saglik` sahipsiz dosya ve kaynak kayması bakar. Anlam (çelişen karar, test edilemez kabul, amaçsız madde, kod ↔ karar) hiçbir yerde bakılmıyor.
- Yakın parçalar: risk aşaması (MOT-BAS-1n, deneme), kapanış aşaması (MOT-BAS-1o, kod kapısı), süzgeç ve karar hafızası (§8.3), kos durma nedenleri (§26), açılış kancası (`kanca.baslangic`).
- Kişi kararları: K-0042 düzeltme, K-0043 tetikleme, K-0044 alan (MOT-SRG); K-0040 plan mode akışı (sorgu da aynı: inceleme salt okuma, yazım onaydan sonra).

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| github/spec-kit | 151529 | 2026-11-25 | MIT | Python | 3 | ilham | `analyze`: salt okuma çapraz belge denetimi, 6 geçiş, 4 önem, ≤50 bulgu + taşma özeti, düzeltme onayla; `clarify`: ≤5 soru, Etki × Belirsizlik, önerili seçenek |
| bmad-code-org/BMAD-METHOD | 55792 | 2026-11-26 | NOASSERTION | Python | 2 | ilham | adversarial review: sıfır bulgu = yeniden bak, yanlış pozitifi insan süzer, bilgi asimetrisi; elicitation: ön-ölüm, red team |
| phuryn/pm-skills | 28340 | 2026-11-08 | MIT | — | 2 | ilham | strategy-red-team: yük taşıyan varsayımlar, en ucuz test edilen önce |
| alirezarezvani/claude-skills | 30539 | 2026-11-26 | MIT | Python | 1 | ilham | challenge: ön-ölüm; varsayım, bağımlılık, yürütme riski |
| mohitagw15856/pm-claude-skills | 1608 | 2026-11-26 | MIT | JavaScript | 1 | reddet | persona red team; çıktı uzun, kayıt ve tetik yok |
| Rune-kit/rune | 96 | 2026-11-26 | MIT | JavaScript | 1 | reddet | adversary: geri dönüşü pahalı plan; küçük, bakımı belirsiz |
| npryce/adr-tools | 5788 | 2024-04-25 | NOASSERTION | Shell | 2 | ilham | karar "superseded by": eski karar silinmez, yerine geçen bağlanır |

## Sorgular

- GitHub / web: spec-driven geliştirmede çapraz belge tutarlılık denetimi ve netleştirme soruları; plan ve mimari kararlar için ön-ölüm, red team, adversarial review skill'leri; karar kaydında "yerine geçti". Yalnız README ve komut metni okundu, kod indirilmedi.

## Seçilen yol

İki katman. (1) Motor taraması: kod, jeton harcamaz; 9 geçiş — A çelişen karar, B kod ↔ karar, C CLAUDE.md ↔ harita, D amaçsız madde, E test edilemez kabul, F yinelenen açık madde, G bayat bağ, H kilometre sırası ters bağımlılık, I denemesiz riskli karar. (2) Anlam incelemesi: motor ≤ 4 KB paket verir, Claude (bilgi asimetrisi için alt ajan) üç mercekle bakar; yarım projede dördüncü mercek MOT-BAS-10. Bulgular tek kayıtta; mekanik olan yamalanır, anlam değiştiren süzgeçten tek turda sorulur. Tetik: hat aşaması `sorgu`, eşik + kilometre ile açılış önerisi, KRİTİK bulguda kapı ve kos durur.

## Neden hazırı değil

Bulunanların hepsi yalnız istem: kayıt, tetik, harita biçimi, karar hafızası, kod kapısı yok; spec-kit kendi belge düzenine (spec / plan / tasks) bağlı. yh standart kitaplıkla kalır, ucuz denetimi kod yapar; yöntemler (geçişler, önem, soru sınırı, ön-ölüm, yerine geçen karar) ilham olarak alınır.

## Lisans

Kod alınmaz; yalnız yöntem ilhamı. Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-SRG

- 1 yh-sorgula: yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala; mekanik düzelt, anlamı kişiye sor (F-0009)
  - 1a Komut yüzeyi: yh sorgula tara|paket|bulgu|uygula|durum, commands/yh-sorgula.md, reference/sorgula.md, TASARIM §27
  - 1b Motor taraması: A–I geçişleri, önem, en çok 50 bulgu, _durum/sorgu.json + sorgu olayı (test)
  - 1c Anlam paketi + mercekler: yük taşıyan seçim ≤ 4 KB; amaç uyumu, ön-ölüm, varsayım saldırısı; alt ajan; kanıtsız bulgu düşer
  - 1d Yarım proje modu: 2d sonrası sorgu MOT-BAS-10'un 3 sorusunu çalıştırır; 2e ondan sonra
  - 1e Düzeltme: mekanik yama; anlam en çok 5 soru (Etki × Belirsizlik, önerili); yerine:: karar; bulundu:: madde; kisi:: karar (test)
  - 1f Tetikleme: hat sorgu aşaması + kapanış engeli; eşik / kilometre açılış önerisi (kanca); KRİTİK bulguda kos DUR (test)
  - 1g Skill algısı: SKILL.md kural + açıklama, niyet_bul sorgu niyeti (test)
  - 1h Uçtan uca: yanlış karar ekili örnek harita → bulgu, soru, yerine geçen karar, madde (test_uctan_uca); bu depoda kuru koşu, sonuç kişiye

## Etki

- Yeni alan MOT-SRG (Motor › Sorgu).
- MOT-BAS-10 sorgu altyapısına bağlanır (MOT-SRG-1c); MOT-BAS-2 sırası: 2d → sorgu (MOT-BAS-10) → 2e.
- `sablonlar/yazilim/sablon.toml` aşama listesi: `duzen` → `sorgu` → `kapanis`; `yh hat kapanis` engeline sorgu eklenir.
- `kanca.baslangic`, `kos.sonraki`, `beyin.niyet_bul`, `skills/yh/SKILL.md`, yeni `commands/yh-sorgula.md` ve `skills/yh/reference/sorgula.md`; `docs/TASARIM.md` §27.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-1a|MOT-SRG-1a]], [[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-1b|MOT-SRG-1b]], [[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-1c|MOT-SRG-1c]], [[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-1d|MOT-SRG-1d]], [[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-1e|MOT-SRG-1e]], [[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-1f|MOT-SRG-1f]], [[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-1g|MOT-SRG-1g]], [[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-1h|MOT-SRG-1h]], [[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-1|MOT-SRG-1]]
<!-- /yh:baglar -->
