---
tur: fikir
id: F-0019
durum: yerlesti
kaynak: kisi
tarih: 2026-11-28
boyut: L
merdiven: 2
dogrulandi: evet
maddeler: mot-hrt-19, mot-hrt-19a, mot-hrt-19b, mot-hrt-19c, mot-hrt-19d, mot-hrt-20, mot-hrt-20a, mot-hrt-21, mot-hrt-21a, mot-hrt-22, mot-hrt-22a, mot-hrt-22b, mot-hrt-23, mot-hrt-23a, mot-hrt-23b, mot-hrt-23c, mot-hrt-23d, mot-hrt-24, mot-hrt-24a
ilerleme: 19/19
uygulandi: 2026-11-30
---
# F-0019 Obsidian rahatlığı harita paneline; Obsidian kalkar

## Amaç

Not okuma, bağ gezintisi, geri bağlantı, not araması, canlı adımlar ve BEYİN salt okuma harita panelinde; Obsidian parçaları kalkar

## Kabul

- Obsidian kapalıyken panelden: madde → bağlı not → `[[bağ]]` → başka not → geri bağlantılar → not araması → BEYİN notu → canlı adımlar (kişinin gözü).
- Depoda Obsidian'a özel kod kalmaz: yh-agac, Harita.canvas, obsidian:// açma (test).
- BEYİN'e yazılmaz; yolu depoya girmez (VS Code kullanıcı ayarı).
- Testler, ruff, mypy, node sınaması temiz.

## Boyut gerekçesi

L: 6 dal; eklenti JS + kokpit.js (okuyucu, bağ, arama, canlı çekmece, BEYİN), motor (cizim, hat, cli, kurulum) silme, belgeler. Dış kasa (BEYİN) depo dışında.

## İç tarama

- `yh sor benzer`: yalnız MOT-GOR-1g "Obsidian'ı açma" (kapalı); yeni fikir.
- K-0071: VS Code paneli ana harita, Obsidian isteğe bağlı; yh-agac ve Harita.canvas varsayılandan çıktı.
- Panel Obsidian'dan bağımsız: `_durum/harita.json`, `kos_canli.json`, md tarama (`eklenti/yh-harita/extension.js` `mdler`, `bul`).
- Depoda `.obsidian/` yok, dataview bloğu yok; 705 `[[bağ]]` var.
- Obsidian izleri: `kurulum.py` `EKLENTI_HEDEF`, `cizim.py` `obsidian_url/obsidian_ac/obsidian_istendi`, `cli.py` `ac` ve `--eklenti`, `hat.py` canvas açma, `eklenti/yh-agac`, `tests/js/agac_sinama.js`, `agac.json` (sunum, adlandir da okuyor: denetlenir).
- MOT-KOS-39: `_durum/CANLI.md` adım notu, hap adım sayısı.
- Kişi kararları: K-0095 (BEYİN de panelden, salt okuma), K-0096 (yh-agac ve Harita.canvas silinsin).

## Dış tarama

Merdiven 2'de durdu: VS Code md önizlemesi `[[bağ]]` ve geri bağlantıyı çözmüyor; Foam benzeri eklentiler kişiye ek kurulum getirir, eklenti bağımlılıksız kalmalı. Dış tarama gerekmez.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

Yok.

## Seçilen yol

Var olan panel üstüne en küçük yapı: eklenti dosyayı okur (yol doğrulanmış), kokpit.js küçük md çizer; bağ ve geri bağ çözümü eklentide; BEYİN `yh.ekKasalar` ayarıyla salt okuma. Obsidian parçaları silinir.

## Neden hazırı değil

Hazır VS Code not eklentisi kişiye ve her kuran projeye ek kurulum yükler; panel zaten dosyaları okuyor, eksik yalnız çizim ve bağ çözümü.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-HRT

- 1 Not okuyucu panel içinde: not gövdesi, bağ gezintisi, geri bağlantı (F-0019)
  - 1a Eklenti not isteği: yol doğrulama (yalnız yol-haritasi/ ve ek kasalar), ön bilgi atılır, alanlar sadeleşir; kokpit.js küçük md çizici; node sınaması (test)
  - 1b Bağ çözümü: [[ad]], [[ad#bölüm]], [[ad|takma]] dosya adıyla; tıklayınca panelde açılır; Geri / İleri; çözülmeyen soluk (test)
  - 1c Geri bağlantılar: bu nota bağlanan notlar; önbellek, dosya değişince düşer (test)
  - 1d Okuyucuda Editörde aç düğmesi; madde ayrıntısındaki karar / sorun / ders okuyucuda açılır (test)
- 2 Notlarda arama panelde
  - 2a Arama kutusu not adı ve gövdede de arar, en çok 50 sonuç, okuyucuda açılır (test)
- 3 Canlı adımlar panelde
  - 3a Hapa tıklayınca CANLI.md son adımlar çekmecesi; dosya izlenir, canlı yenilenir (test)
- 4 BEYİN salt okuma panelde
  - 4a yh.ekKasalar VS Code kullanıcı ayarı; depoya yol girmez; boşsa sekme yok (test)
  - 4b BEYİN sekmesi: 00_INDEX.md açılır, arama ve bağ orada da; yazma yok (test)
- 5 Obsidian izlerini sil
  - 5a yh-agac eklentisi, agac_sinama.js, kurulum --eklenti ve EKLENTI_HEDEF, obsidian://yh-agac silinir; agac.json başka okuyan yoksa o da (test)
  - 5b Harita.canvas üretimi ve dosyası kalkar; hat.py son dalda paneli ya da Harita.html'i açar (test)
  - 5c yh ac paneli ya da Harita.html'i açar; obsidian_url ve obsidian_ac kalkar (test)
  - 5d Belgeler: TASARIM §11.3–11.4, README, skills/yh, CHANGELOG; K-0071 yerine Obsidian kaldırıldı kararı
- 6 Uçtan uca Obsidian'sız
  - 6a Obsidian kapalıyken kabul yolu panelden yürür; kurulu eklenti yenilenir (kişinin gözü)

## Etki

- K-0071'in "Obsidian isteğe bağlı" hâli "Obsidian yok" olur (5d yeni karar).
- BEYİN yolu kişinin VS Code ayarında; başka projede ayar boşsa sekme görünmez.
- Harita.html tarayıcıda dosya okuyamaz: not okuyucu yalnız VS Code panelinde.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-19a|MOT-HRT-19a]], [[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-19b|MOT-HRT-19b]], [[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-19c|MOT-HRT-19c]], [[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-19d|MOT-HRT-19d]], [[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-19|MOT-HRT-19]], [[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-20a|MOT-HRT-20a]], [[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-20|MOT-HRT-20]], [[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-21a|MOT-HRT-21a]], [[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-21|MOT-HRT-21]], [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-22a|MOT-HRT-22a]], [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-22b|MOT-HRT-22b]], [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-22|MOT-HRT-22]], [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-23a|MOT-HRT-23a]], [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-23b|MOT-HRT-23b]], [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-23c|MOT-HRT-23c]], [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-23d|MOT-HRT-23d]], [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-23|MOT-HRT-23]], [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-24a|MOT-HRT-24a]], [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-24|MOT-HRT-24]]
<!-- /yh:baglar -->
