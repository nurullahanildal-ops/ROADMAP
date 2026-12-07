---
tur: fikir
id: F-0063
durum: yerlesti
kaynak: kisi
tarih: 2026-12-04
boyut: XL
merdiven: 5
dogrulandi: hayir
maddeler: mot-dzn-1, mot-dzn-1a, mot-dzn-1b, mot-dzn-2, mot-dzn-2a, mot-dzn-2b, mot-dzn-2c, mot-dzn-3, mot-dzn-3a, mot-dzn-3b, mot-dzn-3c, mot-dzn-3d, mot-dzn-4, mot-dzn-4a, mot-dzn-5, mot-dzn-5a, mot-dzn-5b, mot-dzn-5c
ilerleme: 18/18
uygulandi: 2026-12-07
---
# F-0063 Düzen: her madde yerli yerinde (taşıma, sıra, gereklilik)

## Amaç

Yanlış alanda ya da projede, ters sırada ya da gereksiz maddeyi sorgula bulsun; madde ya da dal kimliği ve bağları korunarak doğru alana ya da motor projeye taşınsın; oluşturma anında da aynı denetim çalışsın

Kişi isteği (2026-12-04): haritadaki bütün planların sırası ve gerekliliği denetlensin; örneğin sürücü projede açılmış ama bir
motor projesini ilgilendiren madde ya da dal o projeye taşınabilsin; projede kaybolmamak için madde oluşturulurken ve sıralanırken
de yer değiştirilebilsin.

## Kabul

- `yh tasi KOD --hedef [proje:]ALAN` maddeyi ya da dalı hedefte yeni kimlikle açar; kaynakta `[-]` ve `tasindi:: <proje>:<yeni kod>`
  yönlendirme satırı kalır (K-0289).
- Bütün `dependsOn` / `bulundu::` / `kaynak::` / blok ref bağları yeniden yazılır; `yh dogrula` iki projede de temiz.
- `--sim` hiçbir dosyaya yazmaz; ne olacağını satır satır söyler.
- Projeler arası taşıma yalnız `[[motor]]` listesindeki, yh kurulu projeye yazar (K-0283); değilse hiçbir şey yazmaz, `/yh-kur` önerir.
- `yh sorgula tara` L (yanlış yer), M (sıra), N (gereklilik) bulgularını kanıtla verir; `uygula` bu bulgulara `tasi` / `sirala` /
  `havuz` cevabını mekanik uygular.
- `yh ekle` ve `yh fikir yerlestir` sonrası yalnız yeni maddeler L / M denetiminden geçer; kişi fikri + tek güçlü aday kendisi taşınır,
  değilse tek soru (K-0290).
- `yh sorgula duzen --tum` sürücü ve motorları tek turda tarar, tek soru listesi verir.
- Testler, `ruff` ve `mypy` temiz; yh-ornek'te ve kişi onayıyla gerçek bir projeler arası taşıma denemesi raporu var.

## Boyut gerekçesi

XL: 5 dal (taşıma çekirdeği, projeler arası taşıma, üç yeni sorgula geçişi + uygula, oluşturma kapısı, tüm projeler turu). İki
projenin haritasına birlikte yazılıyor; bağ yeniden yazımı ve geri dönüş güvencesi gerekiyor; `ekle` ve `yerlestir`e kanca giriyor.

## İç tarama

- `yh sor benzer`: aynı iş yok. Yakın: MOT-SRG-14 (sorgula cevabından fikre, bitti), MOT-BAS-39 (sonda genel denetim, bitti),
  MOT-PRJ-1b (projeler klasörünü tarama ve motor ekleme, açık), K-0195 (araç denetimi önceliği).
- Hazır olan, yeniden yazılmaz:
  - `motor/yolharitasi/sorgu_tara.py`: 11 geçiş (A–K), `_b()` bulgu biçimi, `GECISLER`. D amaçsız madde, F yinelenen açık madde,
    H kilometre sırası ters bağımlılık; L / M / N bunların yanına eklenir, D'yi yinelemez.
  - `motor/yolharitasi/sorgu_uygula.py`: Etki × Belirsizlik puanı, en çok 5 soru, `--cevap S-xxxxxx=…`; yalnız G mekanik.
  - `motor/yolharitasi/proje.py` `coz()`: metinden motor bulma (Türkçe ek); L geçişinin proje adayı buradan.
  - `motor/yolharitasi/ayar.py` `motorlar()`: `[[motor]]` listesi; yazma izni sınırı (K-0283).
  - `motor/yolharitasi/fikir.py` `motor_fikir_ac`: hedefte kart açma, `geldigi:` kaynak izi.
  - `motor/yolharitasi/adlandir.py`: `git mv` + `[[bağlantı]]` güncelleme deseni (bağ yeniden yazımında kullanılır).
  - `yh sira duzenle`, `yh ayarla`, `yh bagla`, `yh dogrula`: sıra yazımı, tek alan değişikliği, bağ, döngü denetimi.
- Eksik:
  - madde / dal taşıyan, kimlik değiştiren komut yok;
  - yanlış alan / proje, eksik sıra bağı ve gereklilik için sorgula geçişi yok;
  - oluşturma anında yer denetimi yok;
  - sürücü ayarında (VAREZ) henüz `[[motor]]` yok, MOT-PRJ-1b açık.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| eyaltoledano/claude-task-master | 28603 | 2026-12-02 | NOASSERTION | JavaScript | 2 | ilham | `move --from-tag --to-tag`; bağ politikası `--with-dependencies` (bağlılar birlikte) / `--ignore-dependencies` (bağ kırılır, uyarı) · liste kaynağı: serbest |
| cli/cli | 47493 | 2026-12-04 | MIT | Go | 1 | ilham | `gh issue transfer`: hedefte yeni numara, eski adres yeniye yönlenir, iki tarafa yazma izni gerekir · liste kaynağı: serbest |
| gastownhall/beads | 29383 | 2026-12-01 | MIT | Go | 1 | ilham | oluşturma anında doğru depoya yönlendirme (önek → depo); Dolt veritabanı ister · liste kaynağı: serbest |
| tfeldmann/organize | 3231 | 2026-12-01 | MIT | Python | 1 | ilham | kurallı taşıma, önce `--sim` deneme; madde kavramı yok · liste kaynağı: serbest |
| MrLesk/Backlog.md | 7583 | 2026-12-04 | MIT | TypeScript | 0 | reddet | tek depo; projeler arası taşıma yok · liste kaynağı: serbest |

## Sorgular

- task manager move task between projects keep id redirect
- github transfer issue to another repository redirect
- task-master move cross-tag with-dependencies
- beads multi-repo routing

## Seçilen yol

Kendimiz (en küçük yeni yapı), dört öneri birlikte (K-0288):
1. `yh tasi`: aynı projede alan değiştirme ve projeler arası taşıma tek komut; GitHub transfer gibi yeni kimlik + yönlendirme
   satırı (K-0289); task-master gibi bağ politikası (`--bagli birlikte|kir`, öntanım: kalan bağ `ikinci:KOD` olur, uyarılır);
   organize gibi önce `--sim`.
2. Sorgula L / M / N geçişleri ve `uygula` cevapları `tasi` / `sirala` / `havuz`.
3. Oluşturma kapısı (beads'in oluşturma anı yönlendirmesi): kişi fikri + tek güçlü aday kendisi taşınır, öteki tek soru (K-0290).
4. `yh sorgula duzen --tum`: sürücü + motorlar tek tur; MOT-PRJ-1b (motor ekleme) ön koşul.
Alan yeni MOT-DZN, öncelik sırada (K-0291).

## Neden hazırı değil

- task-master ve Backlog.md tek proje / JSON tabanlı; yh'nin markdown haritası, blok ref'leri ve olay günlüğüyle birleşmez.
- beads Go + Dolt veritabanı ister.
- `gh issue transfer` GitHub Issues'a bağlı; yh maddesi issue değil.
- organize dosya taşır, madde ve bağ kavramı yok.
- Gereken parçaların yarısı (sorgula, `proje coz`, `motorlar`, `adlandir` bağ güncelleme, `dogrula`) zaten yh'de; kalan standart kitaplıkla.

## Lisans

Kod alınmıyor; yalnız davranış ilhamı. Lisans sorunu yok.

## Yapı taslağı

alan: MOT-DZN

- 1 Taşıma çekirdeği: aynı projede alan değiştirme | dosyalar: motor/yolharitasi/tasi.py, motor/yolharitasi/cli.py, tests/test_tasi.py
  - 1a Madde ya da dal kesip hedef alanda yeni kimlikle yazma | sade: `yh tasi KOD --hedef ALAN [--sim]`; dal alt maddeleriyle gider, hedefte sıradaki boş numara verilir; kaynakta `[-]` + `tasindi:: <yeni kod>` kalır; `--sim` yazmaz, ne olacağını listeler
  - 1b Bağları yeniden yazma ve olay | sade: bütün haritada `dependsOn` / `bulundu::` / `kaynak::` / blok ref eski koddan yeniye; `tasi` olayı; sonunda `yh dogrula` temiz değilse geri alır | sonra: 1a
- 2 Projeler arası taşıma | sonra: 1 | dosyalar: motor/yolharitasi/tasi.py, motor/yolharitasi/proje.py, tests/test_tasi_proje.py
  - 2a Hedef projeyi çözme ve yazma sınırı | sade: `--hedef <proje>:<alan>`, proje adı `proje.coz` ile; yalnız `[[motor]]` listesindeki ve yh kurulu projeye yazar (K-0283); değilse hiçbir şey yazmaz, `/yh-kur` ya da motor ekleme önerir
  - 2b Projeler arası bağ ve kaynak izi | sade: kaynakta kalan madde taşınana bağlıysa bağ `ikinci:<proje>:<kod>` olur; `--bagli birlikte` bağlıları da taşır, `--bagli kir` bağı siler ve uyarır; hedefte `geldigi::`; iki projenin günlüğüne olay | sonra: 2a
  - 2c Motor ekleme ön koşulu | sade: MOT-PRJ-1b'ye bağlı; motor listesi boşsa `yh tasi` neyi eklemek gerektiğini söyler | sonra: 2b
- 3 Sorgula L / M / N geçişleri | sonra: 1a | dosyalar: motor/yolharitasi/sorgu_tara.py, motor/yolharitasi/sorgu_uygula.py, tests/test_sorgu_duzen.py
  - 3a L yanlış yer | sade: maddenin başlık + sade metni başka bir alanla ya da motorla belirgin daha çok eşleşiyorsa bulgu; aday yer ve puanı kanıtta
  - 3b M sıra | sade: ortak `dosyalar::` yolu olup aralarında bağ olmayan açık maddeler; numara sırasına ters bağ; açık maddenin `[-]` maddeye bağı | sonra: 3a
  - 3c N gereklilik | sade: amaçsız (D) + kilometre taşı yok + uzun süre dokunulmamış açık madde için havuz önerisi; D'yi yinelemez | sonra: 3b
  - 3d Uygula cevapları tasi / sirala / havuz | sade: `--cevap S-xxxxxx=tasi|sirala|havuz` mekanik uygular (1 ve 2'yi çağırır); karar `kisi` kaynaklı yazılır | sonra: 3c
- 4 Oluşturma kapısı | sonra: 3 | dosyalar: motor/yolharitasi/komutlar.py, motor/yolharitasi/fikir.py, tests/test_tasi_kapi.py
  - 4a Yeni maddede yer ve sıra denetimi | sade: `yh ekle` ve `yh fikir yerlestir` sonrası yalnız yeni maddelere L / M; kişi fikri + tek güçlü aday kendisi taşınır ve günlüğe yazılır, belirsiz ya da ajan önerisi tek soru (K-0290)
- 5 Tüm projeler tek tur | sonra: 2, 3 | dosyalar: motor/yolharitasi/sorgu.py, skills/yh/reference/sorgula.md, docs/TASARIM.md, commands/
  - 5a Sorgula düzen turu | sade: `yh sorgula duzen [--tum]` sürücü ve motorları L / M / N ile tarar, bulguları tek soru listesinde verir, cevapları uygular
  - 5b Belge | sade: TASARIM §14 ve §27, sorgula reference, `/yh-sorgula` komutu düzen turunu anlatır | sonra: 5a
  - 5c Gerçek deneme | sade: önce yh-ornek'te iki alan arası ve iki proje arası taşıma; sonra kişi onayıyla sürücüden bir motora bir madde; rapor | sonra: 5b

## Etki

- Sürücü projede açılmış motor işi doğru projeye gider; her projenin haritası kendi işini taşır.
- Sorgula yalnız yanlış kararı değil, yanlış yeri, sırayı ve gereksiz maddeyi de yakalar.
- Yeni madde açılırken yanlış yere düşmesi baştan engellenir.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Düzen — her madde yerli yerinde#^mot-dzn-1a|MOT-DZN-1a]], [[Düzen — her madde yerli yerinde#^mot-dzn-1b|MOT-DZN-1b]], [[Düzen — her madde yerli yerinde#^mot-dzn-1|MOT-DZN-1]], [[Düzen — her madde yerli yerinde#^mot-dzn-2a|MOT-DZN-2a]], [[Düzen — her madde yerli yerinde#^mot-dzn-2b|MOT-DZN-2b]], [[Düzen — her madde yerli yerinde#^mot-dzn-2c|MOT-DZN-2c]], [[Düzen — her madde yerli yerinde#^mot-dzn-2|MOT-DZN-2]], [[Düzen — her madde yerli yerinde#^mot-dzn-3a|MOT-DZN-3a]], [[Düzen — her madde yerli yerinde#^mot-dzn-3b|MOT-DZN-3b]], [[Düzen — her madde yerli yerinde#^mot-dzn-3c|MOT-DZN-3c]], [[Düzen — her madde yerli yerinde#^mot-dzn-3d|MOT-DZN-3d]], [[Düzen — her madde yerli yerinde#^mot-dzn-3|MOT-DZN-3]], [[Düzen — her madde yerli yerinde#^mot-dzn-4a|MOT-DZN-4a]], [[Düzen — her madde yerli yerinde#^mot-dzn-4|MOT-DZN-4]], [[Düzen — her madde yerli yerinde#^mot-dzn-5a|MOT-DZN-5a]], [[Düzen — her madde yerli yerinde#^mot-dzn-5b|MOT-DZN-5b]], [[Düzen — her madde yerli yerinde#^mot-dzn-5c|MOT-DZN-5c]], [[Düzen — her madde yerli yerinde#^mot-dzn-5|MOT-DZN-5]]
<!-- /yh:baglar -->
