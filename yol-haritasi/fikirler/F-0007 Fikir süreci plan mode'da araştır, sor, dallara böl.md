---
tur: fikir
id: F-0007
durum: yerlesti
kaynak: kisi
tarih: 2026-11-27
boyut: M
merdiven: 2
dogrulandi: evet
maddeler: mot-bey-4, mot-bey-4a, mot-bey-4b, mot-bey-4c, mot-bey-4d, mot-bey-4e
ilerleme: 6/6
uygulandi: 2026-11-27
---
# F-0007 Fikir süreci: plan mode'da araştır, sor, dallara böl

## Amaç

yh-fikir plan mode'da araştırma + soru-cevap yapar, öneri sunar, onaydan sonra fikri dallara ve maddelere ayırıp haritaya ekler; yerleşim kişiye görünür

## Kabul

- `/yh-fikir <not>` plan mode'a girer (EnterPlanMode). Plan mode içinde yalnız okuma: `sor benzer`, iç / dış tarama, soru turu (AskUserQuestion). Yazan komutlar (`yh karar`, `yh fikir`, `dogrula`, `yerlestir`) plan onayından (ExitPlanMode) sonra.
- Not birden çok iş içeriyorsa bölünür: her iş ayrı fikir ya da var olan maddeye ek; bölme biçimi kişiye tek soruda sorulur.
- Plan dosyasında her fikrin yapı taslağı (alan › madde › alt madde) görünür; kişi onaylamadan haritaya madde girmez.
- `yh fikir dogrula` alt maddesiz ya da boş taslağı reddeder (test).
- Araştırma bulguları ikinci soru turuna seçenek olur (kullan / uyarla / kendimiz), en çok 4 soru.
- `yh sor fikirler` her fikrin yanında yerleştiği maddeleri ve ilerlemeyi (k/n bitti) basar; /yh-fikir sonu da bunu verir (test).

## Boyut gerekçesi

M: komut metni + reference + TASARIM §21 değişikliği ve `fikir.py` / `sorgu` içinde iki küçük kod değişikliği (taslak denetimi, liste çıktısı). Mimari değişmez.

## İç tarama

- `yh sor benzer`: benzer kayıt yok.
- Var: fikir hattı (MOT-BEY-1g, §21): kart, merdiven, `dogrula`, `yerlestir`; soru turu süzgeci (EKL-KUR-1i). `yerlestir` taslağı `- 1` / `  - 1a` olarak dallara ve maddelere zaten ayırıyor.
- Eksik 1: soru turu araştırmadan önce; araştırma bulgusu kişiye soru olarak dönmüyor.
- Eksik 2: kişi F-0001..F-0005'in yerleşip yerleşmediğini göremedi; `yh sor fikirler` yalnız `durum` basıyor, madde ve ilerleme yok.
- Eksik 3: tek notta birden çok iş tek kartta kalabiliyor.
- Kişi kararı K-0040: plan mode'a girer. K-0038: çok işli not bölünür. Bu oturum (2026-11-27) yöntemin ilk örneği oldu.

## Dış tarama

Merdiven 2'de durdu: Claude Code plan mode (EnterPlanMode / ExitPlanMode, salt okuma + onay) platformda var; dış tarama gerekmez.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

Yok (platform özelliği).

## Seçilen yol

Plan mode'u kullan: `/yh-fikir` komutu plan mode'a girer, araştırma ve soru plan içinde olur, plan dosyası fikir kartlarının taslağıdır; onaydan sonra mevcut `yh karar` → `yh fikir` → `dogrula` → `yerlestir` zinciri çalışır. Motor tarafında yalnız taslak denetimi ve `sor fikirler` çıktısı genişler.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-BEY

- 1 Fikir süreci: plan mode'da araştır, sor, onaydan sonra dallara ve maddelere böl (F-0007)
  - 1a /yh-fikir plan mode'a girer: benzer, merdiven ve soru turu salt okuma; yazım onaydan sonra (commands/yh-fikir.md, reference/fikir.md, TASARIM §21)
  - 1b Çok işli not bölünür: her iş ayrı fikir ya da var olan maddeye ek; bölme kişiye tek soru
  - 1c Yapı taslağı zorunlu: alan › madde › alt madde; fikir dogrula alt maddesiz taslağı reddeder (test)
  - 1d Araştırmadan sonra son soru turu: bulgular seçenek olur (kullan / uyarla / kendimiz), en çok 4 soru
  - 1e Görünürlük: yh sor fikirler yerleştiği maddeleri ve ilerlemeyi (k/n bitti) basar; /yh-fikir sonu da (test)

## Etki

- `commands/yh-fikir.md` ve `~/.claude/commands/yh-fikir.md` (kurulum) değişir; kurulum eski komutu bildirir (MOT-KOS-20g).
- `/yh <not>` ile gelen ek notlar aynı plan içinde kalır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-4a|MOT-BEY-4a]], [[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-4b|MOT-BEY-4b]], [[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-4c|MOT-BEY-4c]], [[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-4d|MOT-BEY-4d]], [[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-4e|MOT-BEY-4e]], [[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-4|MOT-BEY-4]]
<!-- /yh:baglar -->
