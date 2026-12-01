---
tur: fikir
id: F-0027
durum: yerlesti
kaynak: kisi
tarih: 2026-11-28
boyut: XL
merdiven: 3
dogrulandi: evet
maddeler: mot-bas-30, mot-bas-30a, mot-bas-30b, mot-bas-31, mot-bas-31a, mot-bas-31b, mot-bas-31c, mot-bas-31d, mot-bas-32, mot-bas-32a, mot-bas-32b, mot-bas-32c, mot-bas-33, mot-bas-33a, mot-bas-34, mot-bas-34a, mot-bas-34b, mot-bas-35, mot-bas-35a, mot-bas-35b, mot-bas-36, mot-bas-36a, mot-bas-36b, mot-bas-36c, mot-bas-36d
ilerleme: 25/25
uygulandi: 2026-12-01
---
# F-0027 Dağınık projeyi kayıpsız toplama: dal, dağılmış kod, ölü kod

## Amaç

Yarım projede dallara, stash'e, yedek klasörlere dağılmış işi kayıpsız tek ana dala topla; ölü ve kopya kodu kişi onayıyla temizle

## Kabul

Geçici dağınık depo (birleşmiş, squash-birleşmiş ve benzersiz üç dal, bir stash, bir yedek klasör, bir ölü fonksiyon, bir
kopya blok): `yh topla tara` hepsini bulur; `yh topla uygula` sonrası tek `main`, taban testleri yeşil; `yh topla dogrula`
kayıp 0 (her eski uç commit arşiv etiketiyle erişilebilir); `yh topla geri` eski hâle döner. Üç iş bitince yarım proje hattı
ve `yh-kur` akışı toplamayı içerir. Test ile.

## Boyut gerekçesi

XL: dış araç deneyi ve kurulumu, envanter (dört tür dağınıklık), kayıpsızlık güvencesi, öneri + tek soru, uygula + geri alma,
kokpit paneli, yarım hat ve kurulum akışına bağlama.

## İç tarama

- `yh sor benzer`: benzer madde yok.
- `ayikla.py`: açık dal / commit'siz iş / TODO için bitir · dondur · at önerisi, tek soru; git'e dokunmaz (dal silme kişiye).
- `bak.py`: dallar, commit'siz iş, stash, defterler; `taban.py`: build / test / lint tabanı; `yarim.SIRA`: yarım hat sırası.
- Ölü kod ve kopya kod taraması yok.
- Bu depo: gece dalı `main`den 150 commit önde, hiç birleştirilmedi; uzak depo yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| git-town/git-town | ? | ? | MIT | Go | 3 | kullan | kişi kararı K-0130; ship always-merge, undo; kurulum kişi onayıyla (winget / sürüm zip) |
| jendrikseipp/vulture | ? | ? | MIT | Python | 3 | kullan | ölü kod, güven puanı; uvx ile geçici, ilk indirme onayla (K-0131) |
| webpro-nl/knip | ? | ? | ISC | TypeScript | 3 | kullan | kullanılmayan dosya / bağımlılık / export; npx ile, onayla (K-0131) |
| kucherenko/jscpd | ? | ? | MIT | TypeScript | 3 | kullan | kopya kod bulucu, çok dil; npx ile, onayla (K-0132) |
| foriequal0/git-trim | ? | ? | MIT | Rust | 2 | ilham | squash-birleşmiş dal tanıma, dry-run deseni |

## Sorgular

- github vulture dead code python license
- github knip find unused files dependencies exports license
- git-trim automatically trims merged branches
- jscpd copy paste detector license
- git-town prune branches sync license; git-town install windows; ship strategy always-merge undo

## Seçilen yol

Hazırı kullan: dal işi git-town, ölü kod vulture + knip, kopya kod jscpd; yh bunları sarar: envanter, arşiv etiketi +
bundle ile kayıpsızlık, tek soru, adım adım uygula ve taban testleriyle denetle, geri al.

## Neden hazırı değil

Araçlar bulur ve uygular ama kayıpsızlık kanıtı (arşiv etiketi, bundle, erişilebilirlik denetimi), Türkçe tek soru ve
haritaya bağlama yok; yh bu katmanı ekler, aracın işini yeniden yazmaz.

## Lisans

git-town MIT, vulture MIT, knip ISC, jscpd MIT: hepsi kişinin makinesinde ayrı program olarak çalışır, depoya kod girmez.
Kurulum ve ilk indirme kişiye sorulur (CLAUDE.md sınırı).

## Yapı taslağı

alan: MOT-BAS

- 1 Deney ve araçlar | sade: Dal aracı denenir, gereken araçların kurulu olup olmadığı bakılır.
  - 1a Dal aracı geçici depoda deney: etkileşimsiz kullanım, uzak depo yokken davranış, birleştirme ve geri alma | sade: Dal aracı denenir; sorusuz çalışıp çalışmadığı ve geri alma kanıtlanır.
  - 1b Araç denetimi: dal aracı, uvx, npx var mı; yoksa Türkçe kurulum adımı, kurmaz sorar | sade: Eksik araç varsa nasıl kurulacağı Türkçe söylenir, sorulmadan kurulmaz.
- 2 Envanter, salt okuma | sade: Projede dağınık ne varsa dokunmadan listelenir.
  - 2a Dallar, stash, worktree, commit'siz iş: önde ve geride, birleşmiş mi, yaş, dosyalar | sade: Her dalın ne kadar iş taşıdığı ve ana dala katılıp katılmadığı bulunur.
  - 2b Kopya ve yedek klasörler: ad deseni ve dosya karması ile ana kodda olmayan ya da farklı dosyalar | sade: Eski ve yedek klasörlerde kalmış farklı dosyalar bulunur.
  - 2c Ölü kod: Python için vulture, JS ve TS için knip; özet haritaya | sade: Hiç kullanılmayan kod ve dosyalar bulunur.
  - 2d Kopya kod: jscpd ile kopyala yapıştır kümeleri | sade: Projede çoğalmış aynı kod parçaları bulunur.
- 3 Kayıpsızlık güvencesi | sade: Hiçbir şey silinmeden önce geri getirilebilir yedeği alınır.
  - 3a Yıkıcı adımdan önce arşiv etiketleri ve bir kez tüm geçmişin bundle yedeği | sade: Her dalın ve rafın ucu etiketlenir, bütün geçmiş tek dosyaya yedeklenir.
  - 3b Topla doğrula: her eski uç commit etiketle erişilebilir mi, değilse dur | sade: Toplamadan sonra kayıp olmadığı denetlenir.
  - 3c Topla geri: etiketten dönüş, dal aracının geri alması varsa o | sade: İstenirse tek komutla eski hâle dönülür.
- 4 Öneri ve tek soru | sade: Her bulgu için ne yapılacağı önerilir, kişiye tek seferde sorulur.
  - 4a Kalem başına öneri: birleştir, taşı, arşivle ve sil, dondur, kişiye; ölü ve kopya kod madde olur | sade: Dal birleşir, taşınır ya da arşivlenir; ölü kod iş olarak haritaya düşer.
- 5 Uygula | sade: Onaylanan toplama adım adım yapılır, her adımdan sonra testler koşar.
  - 5a Onaylı kalemler sırayla, her adımdan sonra taban testleri; kırmızıda adım geri alınır, sorun açılır | sade: Bir adım testi bozarsa o adım geri alınır ve sorun kaydedilir.
  - 5b Ölü kod silme grup başına tek commit, mesajda geri alma yolu; testler yeşilse | sade: Ölü kod silinir ama her silme tek komutla geri alınabilir.
- 6 Görünüm ve belge | sade: Kokpitte toplama paneli ve tasarım belgesinde yeni bölüm olur.
  - 6a Kokpit toplama paneli: envanter sayıları, öneriler, onay düğmeleri | sade: Kokpitte neyin dağınık olduğu ve öneriler görünür, oradan onaylanır.
  - 6b Tasarım belgesine Toplama bölümü ve başvuru notu | sade: Toplamanın nasıl çalıştığı belgeye yazılır.
- 7 Kurulum ve yarım proje akışına bağlama | sade: Bu üç yenilik projeye kurulumda ve yarım projede kendiliğinden çalışır.
  - 7a Yarım hat sırasına toplama envanteri ve toplama adımı; ayıklama dal kalemlerini devreder | sade: Yarım projede toplama sıradaki adım olur; aynı dal iki kez sorulmaz.
  - 7b Keşfe git durumu satırı ve kurulum planına düğmeler ve araç kurulum sorusu | sade: Kurulum planı dal, kaydedilmemiş iş ve uzak depo durumunu gösterir.
  - 7c Kurulum sonrası ve ilk koşu sonunda koşu sonu özeti bir kez gösterilir | sade: Kurulumdan hemen sonra kaydedilmemiş iş varsa Türkçe hatırlatılır.
  - 7d Testler ve belge: yarım hat sıra eşlemesi, keşif git satırı, kurulum akışı | sade: Kurulum ve yarım proje akışındaki yeni adımlar testle denetlenir.

## Etki

Yeni `motor/yolharitasi/topla.py`; `yarim.py` (`SIRA`), `ayikla.py`, `bak.py`, `kesif.py`, `cli.py`, `haritaveri.py`;
`harita/kokpit.js`; `skills/yh-kur/SKILL.md`; `docs/TASARIM.md` (yeni § Toplama, §22.4, §25); yeni `skills/yh/reference/topla.md`;
yeni testler. 7. dal F-0025 ve F-0026'ya bağlı. Kararlar K-0129, K-0130, K-0131, K-0132, K-0134.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-30a|MOT-BAS-30a]], [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-30|MOT-BAS-30]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-30b|MOT-BAS-30b]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-31a|MOT-BAS-31a]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-31b|MOT-BAS-31b]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-31c|MOT-BAS-31c]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-31d|MOT-BAS-31d]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-31|MOT-BAS-31]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-32a|MOT-BAS-32a]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-32b|MOT-BAS-32b]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-32c|MOT-BAS-32c]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-32|MOT-BAS-32]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-33a|MOT-BAS-33a]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-33|MOT-BAS-33]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-34a|MOT-BAS-34a]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-34b|MOT-BAS-34b]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-34|MOT-BAS-34]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-35a|MOT-BAS-35a]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-35b|MOT-BAS-35b]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-35|MOT-BAS-35]], [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-36|MOT-BAS-36]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-36a|MOT-BAS-36a]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-36b|MOT-BAS-36b]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-36c|MOT-BAS-36c]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-36d|MOT-BAS-36d]]
<!-- /yh:baglar -->
