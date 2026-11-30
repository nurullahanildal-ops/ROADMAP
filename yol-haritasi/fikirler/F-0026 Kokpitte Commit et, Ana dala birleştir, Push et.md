---
tur: fikir
id: F-0026
durum: yerlesti
kaynak: kisi
tarih: 2026-11-28
boyut: L
merdiven: 3
dogrulandi: evet
maddeler: mot-hrt-33, mot-hrt-33a, mot-hrt-33b, mot-hrt-33c, mot-hrt-33d, mot-hrt-33e, mot-hrt-34, mot-hrt-34a, mot-hrt-34b, mot-hrt-34c, mot-hrt-35, mot-hrt-35a
ilerleme: 12/12
uygulandi: 2026-11-30
---
# F-0026 Kokpitte Commit et, Ana dala birleştir, Push et, Özel depo aç düğmeleri

## Amaç

Kişi koşu sonunda kaydetme, birleştirme ve uzak depoya gönderme işini kokpitten onay penceresiyle tek tıkla yapsın

## Kabul

Geçici depoda 2 madde + 1 sahipsiz dosya: Commit et 2 commit atar, sahipsiz dosyayı ayrıca sorar; gizli dosya commit'e
girmez; gece dalı Ana dala birleştir ile `main`e katılır ve arşiv etiketi kalır; Push et yerel bare uzak depoya gönderir;
force push yok; birleşmemiş gece dalında Push kapalı ve nedeni Türkçe; sürücü canlıyken dört düğme de ret. Test ile.

## Boyut gerekçesi

L: dört yazan git işlemi (commit, birleştirme, push, depo açma), her biri öneri + uygula ikilisi, eklentide onay penceresi,
kokpit düğmeleri ve geçici depo testleri.

## İç tarama

- `yh sor benzer`: benzer madde yok.
- `kos.madde_commit()` gece dalında madde başına commit atıyor (`add` + `commit --only`); genelleşir, kişi düğmesiyle de çalışır.
- `git.py` salt okunur kalır; yazan işler yeni modüle.
- `extension.js` `eylemKomutu()` komut doğrulama deseni; `calistir()` cevap / iste / dur akışı; kokpit `eylem()` düğmesi.
- `gizlilik.py` gizli bilgi denetimi commit öncesine bağlanır.
- Kararlar: K-0030 (ana dalda commit kişiye), K-0036 (gece dalı otomatik commit), K-0045 (push ve depo açma kişide),
  K-0124 (repo adı ROADMAP'e). Kişinin düğmesi + onay penceresi = kişinin onayı.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| microsoft/vscode | ? | ? | MIT | TypeScript | 1 | ilham | yerleşik Git: commit / push / sync düğmeleri; madde bilgisi yok |
| jesseduffield/lazygit | ? | ? | MIT | Go | 1 | ilham | birleştirme / push akışı, çakışma gösterimi |
| desktop/desktop | ? | ? | MIT | TypeScript | 1 | ilham | acemiye yönelik commit / push / dal birleştirme dili |
| git-town/git-town | ? | ? | MIT | Go | 2 | ilham | always-merge = merge --no-ff; düğme kurulum istemesin diye düz git |
| cli/cli | ? | ? | MIT | Go | 3 | kullan | gh repo create --private --source . --remote origin (kurulu, oturum açık) |

## Sorgular

- github vulture / knip / git-trim / jscpd / git-town lisans ve özellik (README düzeyi)
- git-town ship strategy always-merge squash-merge undo

## Seçilen yol

Kendimiz, en küçük yeni yapı: motor komutları (`yh commit|birlestir|push oneri|uygula`, `yh depo ac`) madde bilgisini
kullanır; eklenti bunları onay penceresinden sonra çağırır. Depo açma `gh` ile (kullan).

## Neden hazırı değil

VS Code yerleşik Git ve lazygit madde başına commit, Türkçe mesaj ve gece dalı kuralını bilmez; git-town kurulum ister,
düğme her projede kurulumsuz çalışmalı. Birleştirme düz `git merge --no-ff` (git-town always-merge ile aynı).

## Lisans

Yeni bağımlılık yok; gh kişinin makinesinde kurulu (MIT), yoksa Türkçe adımlar gösterilir.

## Yapı taslağı

alan: MOT-HRT

- 1 Motor komutları: commit, birleştir, push, depo aç | sade: Kaydetme, birleştirme ve gönderme işleri yh komutu olur.
  - 1a Commit önerisi: madde başına grup ve mesaj, sahipsiz grup, gizli dosya engeli; salt okuma | sade: Neyin hangi işle kaydedileceği önce gösterilir; gizli dosya listeye girmez.
  - 1b Commit uygula: madde başına commit, sahipsiz dosya yalnız kişi derse | sade: Onaylanınca her iş kendi kaydı olur; hiçbir işe ait olmayan dosya sorulur.
  - 1c Birleştir: çakışmayı dokunmadan sına, arşiv etiketi, ana dala birleştir; çakışmada geri al ve anlat | sade: Gece dalı ana dala katılır; çakışma olursa hiçbir şey bozulmadan geri alınır.
  - 1d Push: uzak depo ve önde commit sayısı; birleşmemiş gece dalında kapalı; force yok | sade: Ana dal uzak depoya gönderilir; zorla gönderme hiç yapılmaz.
  - 1e Özel depo aç: gh ile gizli depo ve uzak bağlantı; gh yoksa Türkçe adımlar | sade: Uzak depo yoksa tek tıkla GitHub'da gizli depo açılır.
- 2 Eklenti ve kokpit düğmeleri | sade: Kokpitte dört düğme olur, her biri önce onay penceresi açar.
  - 2a Kokpit koşu sonu panelinde dört düğme; kapalıysa nedeni yazılı | sade: Düğme basılamıyorsa nedeni Türkçe yazar.
  - 2b Eklentide dört yeni mesaj, onay penceresi ve argüman doğrulama | sade: Düğmeye basınca ne olacağı sorulur, onaysız hiçbir şey yapılmaz.
  - 2c Testler: geçici depo ve yerel uzak depo, eklenti komut kurucuları, kokpit | sade: Dört işlem geçici depoda uçtan uca denenir.
- 3 Belge: kişi düğmesi kişinin onayıdır | sade: Düğmenin kişi onayı sayıldığı belgelere yazılır.
  - 3a Tasarım belgesi onay ve koşu bölümleri ile koşu başvurusu notu | sade: Kokpit düğmesinin kişinin onayı sayıldığı ve sınırları belgeye yazılır.

## Etki

Yeni `motor/yolharitasi/gonder.py`; `kos.py` (`madde_commit` genelleşir), `cli.py`, `haritaveri.py`; `harita/kokpit.js`;
`eklenti/yh-harita/extension.js`; `docs/TASARIM.md` §8 / §26; `skills/yh/reference/kos.md`; yeni testler. Bağlı: F-0025
(düğmeler koşu sonu panelinde), YAY-HER-1n (repo adı). Kararlar K-0127, K-0128, K-0133.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-33a|MOT-HRT-33a]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-33b|MOT-HRT-33b]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-33c|MOT-HRT-33c]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-33d|MOT-HRT-33d]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-33e|MOT-HRT-33e]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-33|MOT-HRT-33]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-34a|MOT-HRT-34a]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-34b|MOT-HRT-34b]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-34c|MOT-HRT-34c]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-34|MOT-HRT-34]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-35a|MOT-HRT-35a]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-35|MOT-HRT-35]]
<!-- /yh:baglar -->
