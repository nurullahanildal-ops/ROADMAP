# yol-haritasi (`yh`) — tasarım v2

- **Durum:** tasarım onaylı (kişi kararları 2026-11-26, §19); motor, skill, kancalar, VS Code eklentisi ve kokpit çalışıyor.
  Güncel ilerleme ve sıradaki iş bu satırda tutulmaz: `yol-haritasi/` haritası (`yh simdi`) tek kaynaktır (K-0180).
- **Tek kaynak:** bu dosya. Köken istek, pilot ölçümleri ve kurulum promptu pilot projenin kendi planındadır; bu depoda
  tutulmaz (K-0019).
- **İlk pilot:** büyük, yarım bir yazılım projesi (Python + ses + arayüz). İkinci proje: 3B / donanım projesi.

## 0. Amaç ve kullanım (kişi için)

**Amaç:** Kişi yeni bir projeye başlarken ya da yarım projede kaybolmuşken ona yol gösterir. Doğru planı kurar, doğru analizi yapar, doğru soruyu sorar. Dosyaları düzenler, projenin ana haritasını gösterir; kişi uyurken plan ilerler. Bir konuda ayrıntılı plan çıkarır, benzerlerini bularak proje mimarisine yardım eder. Büyük yarım projelerde yol gösterir ve token tasarrufu sağlar. Projeyle ilgili araştırma yaparak fikri geliştirir. Bir dış ajan da yh'yi sürebilir; sorular kişinin telefonuna gider. Birden çok projeyi tek çalışma alanında toplar: kayıtlı projeler izin engeli olmadan gezilir, kokpitten seçilir; bir asistan (ör. Varez) bu kayıtla işi doğru projeye, o projenin kuralları ve skill'leriyle yönlendirir.

Amacın karşılığı (kaynak: `.yolharitasi.toml` [proje] amac; `00 Proje Tanıtımı` ve README aynı cümleleri taşır):

- yeni proje: başlangıç hattı, fikirden plana; plan bitmeden kod başlamaz (§25);
- yarım proje: "projeme kur", önce salt okuma keşif, içe aktarma ve kapsam (§22);
- doğru plan / analiz / soru: sıralama (§5), sorgulama beyni, toplu ve önerili soru (§8);
- dosya düzeni: tek karar noktası (§10); ana harita: Roadmap, soy ağacı, Bitiş (§11);
- kişi uyurken ilerleme: plan yürütücü ve gece sürücüsü (§26);
- ayrıntılı plan + benzer mimari, araştırmayla fikir: fikir hattı, iç ve dış tarama (§21, §25);
- token tasarrufu: her oturum kalınan yerden, en az okumayla; madde ≤ 2 KB, yalnız gereken § (§2, §9).
- dış ajan + telefon: başka bir ajan da yh'yi sürer; soruları kutuda toplanır, `[kanal] motor` komutuyla kişinin telefonuna gider, cevap `yh cevap` ile döner; sözleşme `skills/yh/reference/kanal.md` (F-0056).

Kişinin yaptığı yalnız şunlar:

1. Yeni sohbette **`/yh`** yazar. Başka prompt yok.
2. İş bitince Claude cevabın sonuna **SONRAKİ ADIM** kartını koyar (§9). Kartta şunlar yazar: yeni sohbet mi, hangi model ve efor,
   kişiden bir şey gerekiyor mu, ne yazılacak. Çoğu zaman yine `/yh`.
3. Soru gelirse toplu gelir: seçenekli, önerili. Bir kez cevaplanır, bir daha sorulmaz (§8.3).
4. **"Nerede kaldık?"** der. Claude kaldığı yeri söyler ve Obsidian'da **`Roadmap`** notunu açar. Not kitabın içindekiler sayfası
   gibidir:
   - bitenlerin üstü çizilidir;
   - yarımların başında `--`, yenilerin başında ★ vardır;
   - ▶ işareti kaldığımız yeri gösterir.
   
   Ayrıca `Harita.canvas` soy ağacı gibi, `Bitiş` ise baştan sona zaman çizelgesi olarak açılabilir (§11).
   Oturum açılınca kaldığımız yer zaten kendiliğinden bildirilir.
5. **Yeni fikir** için "şunu ekleyelim" der (ya da `yh fikir "…"`). Fikir önce araştırılır: projede var mı, hazır açık kaynak var mı
   (en az 2 depo), gerekirse benzer bir program incelenir. Sonra kanıtla birlikte haritada doğru yere konur ve sıraya girer (§21).
6. **Başka bir projede** bu deponun linkini Claude'a verip "projeme kur" der. Claude önce projeyi yalnız okuyarak inceler ve bir
   kurulum planı ("planın planı") sunar; kişi onaylamadan hiçbir şey yazılmaz (§22).

## 1. Neden (ilk pilotta ölçüldü, 2026-11-26)

- "Sıradaki iş" sekiz yerde: binlerce satırlık vizyon yol haritası, haftalardır donuk faz durumu, onlarca plan dosyası (yüzlerce KB),
  ilerleme defteri, faz planları, envanter notu, operatör zinciri, geliştirme istek kutusu. Aynı iş birkaç yerde geçiyor, neyin neyi beklettiği yazmıyor.
- Oturum açılışında okunan: proje CLAUDE.md'si + genel CLAUDE.md + hafıza dizini + defter görünümü ≈ **40 KB** (pilot ölçümü).
  Buna açılan plan bölümleri eklenir.
- Her sonraki oturum promptu elle, uzun yazılıyor; kişi boşluk dolduruyor ("K1 ... K10 (yaz)").

## 2. İlkeler

1. **Tek yer:** "sıradaki iş", "dosya nereye", "sonraki oturum", "bu fikir nereye girer", "bunu nasıl çalıştırırım": hepsini `yh`
   söyler.
2. **Notlar asıl kaynak, gerisi üretilir:** sıra, imleç, pano ve zaman çizelgesi koddan üretilir. Kişinin yazdığı metne kod dokunmaz;
   yalnız kutucuklar ve `<!-- yh:… -->` işaretli bloklar değişir.
3. **Kod okur, model okumaz:** ayrıştırma, sıralama, sorgu ve denetim Python işidir (jeton harcamaz). Oturum yalnız imleci, maddeyi ve
   bağlı plan bölümünü okur.
4. **Kanıtsız "bitti" yok:** commit, test sayısı ya da ölçüm kanıtı gerekir. Maddenin doğrulama komutu varsa çalıştırılır.
5. **Kişi kararı otomasyonu durdurmaz:** madde bekler, iş bağımsız başka bir maddeyle sürer.
6. **Her kural tek yerde:** CLAUDE.md ile skill aynı kuralı iki kez tutmaz (§12).
7. **Standart biçim:** madde alanları Obsidian Tasks standardıdır; özel biçim icat edilmez.
8. **Yalnız Python standart kitaplığı** (3.11+): venv, servis, vektör veritabanı, MCP yok. Bu makinede yeni venv `python.exe`
   Uygulama Denetimi'ne takılıyor; temel Python her yerde çalışıyor.
9. **Tek omurga:**
   - bütün otomasyonlar aynı kimlikleri kullanır: madde, `F-` fikir, `S-` sorun, `K-` karar;
   - aynı olay günlüğüne yazar ve aynı bilgi katmanını kullanır (§23);
   - biri yazdığını öteki okur, hiçbiri aynı şeyi ikinci kez hesaplamaz;
   - dizinler karmayla tutulur, yalnız değişen yenilenir.

## 3. Parçalar

| Parça | Nerede | Projeden projeye |
|---|---|---|
| Motor + skill + eklenti | bu depo (`C:\Projeler\yol-haritasi`) | aynı; sürümlü |
| Proje ayarı | proje kökünde `.yolharitasi.toml` | kategoriler, kasa yolu, kurallar, bitti tanımı, efor tablosu, kaynaklar |
| İçerik | projenin Obsidian kasasında `yol-haritasi/` | projenin kendisi |

```
C:\Projeler\yol-haritasi\
  docs/TASARIM.md                bu dosya
  CLAUDE.md                      depo kuralları
  motor/yolharitasi/             Python paketi (standart kitaplık); `python -m yolharitasi <komut>` = `yh`
  sablonlar/yazilim|donanim-3b/  kategori seti, bitti tanımı, madde şablonları, efor tablosu
  skills/yh/SKILL.md             kısa: ne zaman, 11 kural, niyetler, komutlar
  skills/yh/reference/           bicim, siralama, beyin, devir, dosya, fikir, hat, kos, sorgula, topla (.md; yalnız gerekince,
                                 hat.md bölüm bölüm: `yh hat bolum`)
  skills/yh-kur/SKILL.md         "projeme kur": keşif + kurulum planı (§22; yalnız kurulumda yüklenir)
  baglayicilar/                  hafiza (proje dersleri, depo içinde; `yh init` açar), isteğe bağlı: beyin (BEYİN, yalnız okunur),
                                 dosya-adaptörü (projeye özgü dosya motoru); isteğe bağlılar varsayılan kapalı
  commands/yh*.md                /yh ve koşu, fikir, sorgula, ikinci, yapılanlar komutları
  hooks/                         SessionStart (3 satır imleç), Stop (kapatılmamış iş + bağlam), UserPromptSubmit, SessionEnd,
                                 PreCompact (mekanik ara kayıt), PreToolUse / PostToolUse (duraklat, yıkıcı git reddi)
  .claude-plugin/                plugin.json + marketplace.json (eklenti tanımı)
  .claude/agents/yh-isci.md      plan yürütücü işçisi (korunan yol)
  eklenti/yh-harita/             VS Code harita paneli (extension.js)
  harita/                        kokpit sayfası (kokpit.js, harita.html)
  yh.py · kur.py · kur_kullanici.py   motor başlatıcısı, proje kurulumu, hesap kurulumu
  .github/workflows/ci.yml       Windows + Ubuntu, Python 3.11 / 3.12: test, çalışma ağacı temiz, ruff, mypy
  tests/                         örnek kasa (Türkçe dosya adları); testler depoya yazmaz (K-0181)
  yol-haritasi/                  motorun KENDİ haritası (Y1'den itibaren; kendi yöntemiyle ilerler)
```

`.yolharitasi.toml` örneği (yazılım projesi):

```toml
bicim = 1

[proje]
ad = "ÖRNEK"
kod = "ORN"
sablon = "yazilim"
kasa = "docs"                     # Obsidian kasası kökü
harita = "docs/yol-haritasi"

[bilgi]
planlar = "docs/plans"
ad_kalibi = "{id}-{kisa}.md"

[kurallar]
korunan_yollar_kaynagi = "proje.config:CORE_PATHS"   # tek kaynak kodda, burada kopyası yok
kisi_gereken_kategoriler = ["GUV", "YON"]
otonom_kapsam = ["test", "kod", "dosya_adi", "sira", "kucuk_yeniden_plan", "kisi_fikri_yerlestir"]
her_zaman_sor = ["§8", "push", "gizli", "MADR", "CLAUDE.md", "silme", "kurulum"]

[dosya]
motor = "yerlesik"                # "yerlesik" | projenin kendi adaptörü (python -m <paket>.dosya)
kok_kaynagi = "config/veri.toml"
vendor = "vendor"                 # "uyarla" kararıyla alınan dış kod (§23.3)

[arastirma]
ag = "izinli"                     # izinli | sor | kapali (yeni projede varsayılan "sor")
indirme = "sor"                   # depo kodu indirmek: yalnız "uyarla" adayı ve kişiye sorarak
hafiza = "beyin"                  # projeler arası araştırma özeti: beyin | yerel (~/.yolharitasi/arastirma); dersler değil

[baglayicilar]
hafiza = "yol-haritasi/hafiza"    # proje dersleri, depo içinde, köke göre (F-0002); `yh init` yazar
beyin = "C:/…/BEYIN"              # isteğe bağlı: BEYİN dersleri okunur, yazılmaz (K-0012)

[tersine]
araclar = ["rea", "ghidra"]       # makinede kurulu olanlar önce; her inceleme kişiye sorulur

[kaynaklar]
planlar = "docs/plans/*.md"
defter = "docs/PROGRESS.md"

[surucu]
kademe = 1                        # 1 = yalnız /yh; 2 = VS Code döngüsü; 3 = gece operatörü (ayrı onay)
```

## 4. Harita yapısı

```
Kategori (ana dal)          UI-UX                                      kategoriler/UI-UX.md
 └─ Alan (bir not)          Ajanlar ekranı                             alanlar/UI-UX/Ajanlar ekranı.md
     └─ Madde               1  Tüm ajanlar kart olarak sıralanır
         └─ Alt madde       1a Kartın üstünde ajanın adı
                            1b Kartın üstünde ajan görseli
                                └─ 1b-1 (gerekirse)
Kilometre taşı              M2 "Yeni arayüz tek başına yeter"          kilometre/M2 ….md
```

- **Kimlik:** alan kodu + numara, ör. `UI-AJN-1b` (Tasks `id` alanında küçük harf: `ui-ajn-1b`). Kimlik değişmez, numara yeniden
  kullanılmaz. İş sırası numaradan bağımsızdır (§5).
- **Yaprak:** tek oturumluk, kabulü sınanabilir iş. Daha büyükse bölünür. Üst madde, altındakilerin hepsi bitince kendiliğinden biter.
- **Alan notu en çok ~8 KB:** büyürse bölünür (denetim uyarır). `yh ekle` dolan nota (~6 KB; kanıt / soru alanlarına pay)
  yazmaz: yeni madde aynı kodlu devam notuna (`<ad> 2.md`, `(2. parça)`) gider, alt madde `ust:: <üst id>` ile üstüne
  bağlanır; ağaç, sıra ve kendiliğinden bitme notlar arasında aynı işler (MOT-BAS-7).
- **Kilometre taşı:** kişinin gözünde anlamlı ara hedef, ör. "M1 sesli konuşma yalnız ağ geçidinden". İçinde bir cümle hedef, bitti
  tanımı ve bağlı alanlar durur. Projenin bitişi son kilometre taşının bitişidir. Pano ve Bitiş görünümü bunlara göre çizilir.

**Madde biçimi (Obsidian Tasks standardı, Dataview yazımı):**

```markdown
---
tur: alan
kategori: "[[UI-UX]]"
kod: UI-AJN
kilometre: "[[M2 Yeni arayüz tek başına yeter]]"
efor: sonnet-medium
kaynak: ["[[R-102-u3-arayuz-plani#4c]]"]
---
# Ajanlar ekranı

Amaç: şirketin bütün ajanları tek ekranda, ne yaptıkları görünür.

- [x] **1** Tüm ajanlar kart olarak sıralanır [id:: ui-ajn-1] ^ui-ajn-1
  - [x] **1a** Kartın üstünde ajanın adı [id:: ui-ajn-1a] ^ui-ajn-1a
  - [ ] **1b** Kartın üstünde ajan görseli [id:: ui-ajn-1b] [dependsOn:: med-agv-2] ^ui-ajn-1b
    - kabul:: 12 ajanın 12'sinde görsel; kart başına çizim < 2 ms
    - boyut:: M
- [ ] **2** Kartlar tıklanabilir, ayrıntı penceresi açılır [id:: ui-ajn-2] ^ui-ajn-2
  - [?] **2a** Ayrıntıda "işi durdur" düğmesi [id:: ui-ajn-2a] ^ui-ajn-2a
    - soru:: düğme her ajanda mı, yalnız çalışan işte mi?
```

- **Kutucuklar:** `[ ]` bekliyor · `[/]` yapılıyor · `[x]` bitti · `[-]` iptal (bu dördü Tasks standardı) · `[!]` engelli · `[?]` kişi
  kararı (bu ikisi Tasks'ta özel durum olarak tanımlanır). Bitti ve iptal hiçbir zaman engelli sayılmaz (Tasks kuralı).
- **Görev satırında:** yalnız `[id:: …]`, `[dependsOn:: …]` (virgülle birden çok) ve sonda `^id` blok bağlantısı (tıklanınca o
  maddeye gider).
- **Alt satırda (görev olmayan liste öğesi):**
  - `kabul`, `boyut` (S / M / L), `efor`, `kisi` (karar / el / §8), `oncelik` (P0–P3);
  - `soru`, `sorun`, `dogrulama` (komut), `dosyalar` (paralel iş için);
  - `bulundu` (iş sırasında bulunduysa: hangi maddede), `onay:: havuz` (fikir; sıraya girmez).
- **Kategoriler** şablondan gelir. Yazılım şablonu örneği (ilk pilottan, 17 tane); içe aktarma sonunda küçük kalanlar birleşir:
  - UI / UX, XR / gözlük, Ses, Backend / Çekirdek, Ajanlar ve Şirket, Beyin ve modeller, Hafıza ve öğrenme;
  - Kendini geliştirme, Ayarlar ve cihazlar, Güvenlik ve onay, Atölye / 3B / tarama, Medya, Sosyal / PR;
  - Altyapı, Test / ölçüm, Yönetim ve kararlar, Dış departmanlar (yalnız bağlantı).
  
  Kural: ekranın görünüşü UI'da durur; ayarın kendisi (kaydı, uygulanması) Ayarlar'da durur, UI maddesi ona bağlanır.

## 5. Sıralama

**Sıraya giremez:**
- bağımlılığı bitmemiş madde;
- `[?]`, `[!]`, `[-]` ya da havuzdaki madde;
- üstü kişi kararı bekleyen madde;
- döngüdeki maddeler (denetim, döngüyü adıyla gösterir);
- `kisi_gereken` kategoride olup otomatik sürücüde çalışan madde;
- son evre maddesi (yayın, son güvenlik denetimi; F-0040), proje bitmeden: aşağıdaki kapı.

**Son evre kapısı** (F-0028, F-0040): `evre:: son` maddesi ve şablonun son evre maddesi (`sonmadde::`; `evre::` alanı silinse ya
da değişse de son evre sayılır), son dışı açık yaprak varken sıraya girmez. Kapıyı yalnız proje bitişi ya da kişinin
`yh evre ac son` demesi açar; `yh evre kapat son` geri kapatır.
- `onay::`, kişi cevabı, cevapla öne alma ve panel isteği kapıyı açmaz, maddeyi öne çekmez (MOT-KOS-60a, 60b).
- Kapı kapalıyken `[/]` kalmış son evre maddesi imleç olmaz; devir kartı onu `[ ]`'e çevirir, nedenini yazar (60c).
- Zorla başlamış olsa da kapı kapalıyken `yh bitti` kapatmaz (60d).
- Son güvenlik denetimi aynı kurala girer (60d): kapı kapalıyken kapsam / kurulum sorusu sorulmaz (`yh guvenlik denetim sor`),
  istem verilmez (`yh guvenlik paket`); `yh guvenlik denetim` nedenini söyler. `yh guvenlik al` bulguyu kayda eşler, madde
  kapı açılınca kapanır.

Kapı açıkken de son evre maddesi sıranın en sonundadır; aşağıdaki öne çıkma ondan sonra gelir.

**Hazır maddeler şu sırayla öne çıkar:**
1. açık sorunu çözen madde (P0);
2. canlıyı bozan iş (P1);
3. önünü açtığı iş sayısı (kritik yol);
4. elle verilen öncelik;
5. aynı alan ve aynı depo (bağlam değişmez);
6. numara sırası.

**Önem sırası yazımı** (F-0041, K-0205): `yh sira duzenle --uygula` açık yapraklara önceliği yazar: sorun çözümü P0 > "hemen"
fikir P1 > çok iş açan P2 > öteki, iç onarım ve son evre P3; kişinin yazdığı öncelik korunur. `yh fikir yerlestir` sonunda
kendiliğinden çalışır. İç onarım (K-0232): koşucunun yolda bulduğu `bulundu::` işi (`ice::` / `kaynak::` yok) `sorun::`
taşısa da P0 olmaz; açık iç onarım tavanı `[kos] ic_onarim_tavan` (öntanım 5) dolunca `yh ekle --bulundu` yeni işe
`kuyruk:: sonra` yazar, iş tavanın altına inilene kadar sıraya girmez (motor: `ic_onarim.py`). Her yazımda olay günlüğüne `sira_duzenle` düşer (`sayi`, `maddeler`: kod, öncelik, katman); yazacak şey yoksa olay yazılmaz.

Oturum başına tek `[/]` olur (EKL-KUR-3d): `basla` olayı oturum kimliğini (`CLAUDE_CODE_SESSION_ID`; terminalde boş = kişi)
yazar. Paralel koşuda (`[kos] paralel` N > 1, §26) yuva başına oturum `yuva-K` olur ve aynı kural yuvalar arasında da işler: çakışan iş eşzamanlı başlamaz.
Farklı oturumlar paralel yürür, ama aynı alanda ya da ortak `dosyalar` yolunda iki `[/]` olmaz. Başka oturumun `[/]` işi
yalnız sahibi kapanınca (`SessionEnd` kancası `oturum_kapandi` yazdı ya da `[kos] oturum_sn`'den uzun ses yok) devralınır
(`devral` olayı); kişi `yh basla <ID> --devral` ile zorlar. Sıra not dosyalarına yazılmaz; yalnız üretilen dosyalarda durur.

## 6. `/yh` akışı ve komutlar

**`/yh` tek giriştir:**
1. `yh sor kaldigimiz_yer` çalışır (≤ 1 KB). Sağlıkta uyarı varsa tek satır eklenir. Kritik yolda bekleyen bir soru varsa önce soru
   turu önerilir.
2. Yarım iş varsa onu sürdürür; yoksa imleçteki maddeye `basla` der.
3. `yh goster <ID>` ile maddenin kendisini okur. Çıktıda maddenin dosyaları, o dosyalara ait en çok 3 ders ve fikirden geldiyse
   araştırma ve lisans notu da yer alır (§23). `yh kaynak <ID>` ile yalnız bağlı plan bölümünü okur.
4. Büyük ya da riskli yaprakta (`boyut:: L`, `kisi`, korunan yol) önce uygulama planını maddeye yazar. Bu plan süzgeçten geçer:
   otonom kapsamdaysa iş sürer, değilse soru olur.
5. İşi yapar, `yh bitti <ID> --kanit "…"` der. Doğrulama komutu çalışır; geçmezse madde kapanmaz.
   Büyük iş (kendisi ya da üstü `boyut:: L` / `XL`) ayrıca salt okuma denetçiden geçer (MOT-DVR-19a): kanıtlı, güveni
   ≥ 80 bulgu varsa ya da denetçi sonuç vermezse kapanmaz. Ayar: `[kos] kapanis_denetimi` (öntanım açık),
   `denetim_model` (`sonnet`), `denetim_sn` (540; `yh bitti` en çok bu kadar bekler). Ayrıntı: `skills/yh/reference/kos.md`.
6. Bağlam ve alan izin veriyorsa aynı alanda sıradaki yaprağa geçer.
7. Sonunda `yh devir` kartını cevaba koyar (§9).

Türevleri: `/yh <ID>` (belli bir maddeyi seç), `/yh sorular` (soru turu), `/yh pano` (durum özeti).

Slash komutları (`commands/*.md` ön bilgisinden üretilir; README ile aynı tablo, `komutlar.md_tablo()`):

<!-- komut-tablosu:basla -->
| Komut | Ne yapar |
|---|---|
| `/yh-fikir` | Yeni fikir: soru turu, araştırma, haritaya yerleştirme |
| `/yh-ikinci` | İkinci ajan: koşu sürerken seçtiğin madde, çakışma denetimiyle |
| `/yh-kos` | Koşu: işler sırayla yürür, sen durdurana kadar sürer (dur, durum) |
| `/yh-sorgula` | Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala |
| `/yh-soru` | Ters giden konuyu teşhis et: kanıt, kök neden, soru turu, fikre devir |
| `/yh-yapilanlar` | Son koşuda yapılanlar, sade dille (tum = başından beri) |
| `/yh` | Kaldığın yerden sür (boş = devam) |
| `/yh <ID>` | O maddeyi başlat |
| `/yh sorular` | Bekleyen soruları tek turda sor |
| `/yh pano` | İlerleme + harita paneli |
| `/yh <not>` | Önceki çıktıya ek not |
| "projeme kur" | `yh-kur` skill'i: keşif + kurulum planı |
<!-- komut-tablosu:son -->

Motor alt komutları:

| Komut | Ne yapar |
|---|---|
| `sor <niyet / metin>` | sorgulama beyni (§8) |
| `simdi` · `goster <ID>` · `kaynak <ID>` | imleç · madde (≤ 2 KB) · bağlı plan bölümü |
| `basla` · `bitti --kanit` · `iptal` | durum değiştirir, olay yazar, yeniden sıralar |
| `sorun <ID> …` | §7 |
| `ekle <alan> "başlık" [--ust] [--dependsOn] [--bulundu <ID>]` | sıradaki boş numarayla madde ekler |
| `devir` | SONRAKİ ADIM kartı (§9) |
| `fikir "başlık"` · `fikir arastir / dogrula / yerlestir / reddet <F-ID>` | fikir hattı (§21) |
| `kur --kesif` | başka projede salt okuma keşif, kurulum planı girdisi (§22) |
| `plan` · `karar` · `rapor <ID>` | bilgi dosyası açar: yer ve ad ayardan gelir (§10) |
| `yer <katman> <ID>` · `yayinla <dosya> <ID>` | dosya yeri (§10) |
| `dogrula` · `saglik` · `kapsam` | biçim / döngü · bakım (§14) · içe aktarmada kaybolan satır |
| `uret` · `init` · `goc` · `anlik` / `fark` | görünümler · yeni proje · biçim göçü · onay anı karşılaştırması |

## 7. Sorun ve yeniden planlama

`yh sorun <ID> --baslik "…" --tur engel|hata|karar|dis|borc|guvenlik|skill [--ciddiyet kritik|yuksek|orta|dusuk] [--cozum yeni|fikir|<ID>] [--kategori X]`

`--cozum fikir`: çözüm yeni bir yetenek gerektiriyorsa fikir hattından geçer (§21). "Hazırı yazma" kuralı sorunlarda da geçerlidir;
P0 önceliği korunur.

1. `sorunlar/S-NNNN <kısa>.md` açılır: madde, tür, belirti, kanıt, durum `acik`.
2. Madde `[!]` olur. `--cozum yeni` ise uygun alana çözüm maddesi eklenir; engelli madde ona `dependsOn` ile bağlanır.
3. Çözüm maddesi P0 olur, imleç ona geçer. Bağımsız işler sürer.
4. Çözüm bitince sorun kapanır, madde `[ ]`a döner, sıra yeniden kurulur.

**Türler:**
- `hata`: biten maddede gerileme. Madde `[x]` kalır, çözüm maddesi açılır; istenirse arkasındaki maddeler bekletilir.
- `karar`: madde `[?]` olur, soru süzgece gider.
- `dis`: donanım, şarj, Uygulama Denetimi gibi dış koşul. Madde `bekle::` alanıyla `[!]` olur.
- `borc`: eski bağımlılık, teknik borç (MOT-BAS-2f). Madde değişmez (engellemez); çözüm maddesi P2, madde ona bağlanmaz;
  çözüm bitince sorun kapanır.
- `guvenlik`: güvenlik açığı (MOT-BAS-37a, F-0030); `--ciddiyet` zorunlu, kayda `ciddiyet:` yazılır. `kritik` engel gibi
  davranır: madde `[!]`, çözüm maddesi kendiliğinden açılır, P0, madde ona bağlanır (biten maddede `hata` gibi madde `[x]`
  kalır). `yuksek`, `orta`, `dusuk` yalnız kayıttır: madde ve sıra değişmez; `--cozum` verilirse çözüm P1 / P2 / P3 olur,
  madde bağlanmaz. `yh guvenlik liste [--durum acik|duzeldi|dogrulandi|curutuldu]` (MOT-BAS-37b) kayıtlı açıkları tek
  listede, durumlara göre gruplu ve ciddiyet sırasıyla (kritik önce) gösterir. Durum kayıttan türer: `acik`; kapanmış ve
  eşlemesiz `duzeldi`; kapanmış ve `dogrulama: dogrulandi` ise `dogrulandi`, `dogrulama: curutuldu` ise `curutuldu`.
  `dogrulama:` alanını genel denetim eşlemesi yazar (`yh guvenlik al`); açık kayıtta eşleme satıra `denetim:` diye eklenir.
  Yolda kayıt (MOT-BAS-37c): kos işçi sözleşmesi (`kos.SOZLESME`, `reference/kos.md`) ve skill kuralı, iş sırasında görülen
  açığı (maddeyle ilgisiz olsa da) o anki madde üstüne `yh sorun <ID> --tur guvenlik --ciddiyet …` ile hemen kaydettirir;
  gizli değer kayda yazılmaz; `kritik` işçiyi durdurur (`durum: kapanmadı`).
- `skill`: skill sağlığı (MOT-KOS-64a, F-0051). İşçi denemesinin kaydına çağrılan skill adları yazılır (`skill: [...]`, boş
  liste skill'siz deneme); `olcum.skill_sagligi` skill başına deneme, kapanmayan oranı ve ortanca token çıkarır (`yh kos
  olcum`). En az 3 denemede kapanmayan ≥ %50 ya da token ≥ skill'siz ortanca × 2 ise `yh kos kaydet` sorunu açar: madde
  değişmez, çözüm maddesi P2, süzgeçli soru "bu skill güncellensin mi?" çözüm maddesine düşer. Skill dosyasına kod dokunmaz.

Aynı etiketli ikinci sorun ders notu yazılmadan kapanmaz (`yh ders ekle`, projenin `hafiza/` klasörüne; BEYİN'e yazılmaz, K-0012;
aynı hataya ikinci kez düşme).

**Küçük ve yapısal yeniden planlama:**
- **Küçük** (çözüm maddesi, bağımlılık, öncelik): beyin kendisi yapar, günlüğe nedenini yazar.
- **Yapısal** (alan bölmek / taşımak, iptal, kategori değişikliği): `planlar/<ID>-yeniden-<tarih>.md` öneri notu açılır (eski hâl,
  önerilen hâl, gerekçe, etkilenen maddeler) ve madde `[?]` olur. Kişi onaylarsa `yh uygula <not>`.

## 8. Sorgulama beyni (`yh sor`)

Proje kayıtlarına soru sorar: madde ağı, olay günlüğü, sorunlar, kararlar, dosya kataloğu, git. **Cevabı kod bulur.** Model yalnız
sorunun hangi niyete düştüğünü seçer. Claude Code'da bunu Claude yapar (niyet listesi SKILL.md'de); sesli arayüzlü projede yerel model kapalı
listeden seçer. Serbest metin Türkçe kök sözcüklerle de eşlenir.

### 8.1 Niyetler

| Niyet | Örnek | Neye bakar |
|---|---|---|
| `kaldigimiz_yer` | "En son nerede kaldık?" | son olay + son commit + commit'lenmemiş dosyalar → madde |
| `siradaki` | "Sıradaki iş ne?" | imleç |
| `neden_bekliyor <ID>` | "Mikrofon işi neden bekliyor?" | bağımlılık, sorun, kişi kararı |
| `ne_bitti <zaman>` | "Dün ne yaptık?" | olay günlüğü + kanıtlar |
| `sorunlar` | "Açık sorun var mı?" | `sorunlar/` |
| `bekleyen_sorular` | "Benden ne bekliyorsun?" | `[?]`, soru listesi |
| `dosya_nerede <ad>` | "Kask renderı nerede?" | katalog |
| `ilerleme [kategori]` | "UI ne durumda?", "Proje ne zaman biter?" | ağ sayıları + hız + kilometre taşları |
| `ne_karar_verildi <konu>` | "Isıtma için ne demiştim?" | `kararlar/` |
| `ne_degisti <anlık>` | "Onaydan beri ne değişti?" | anlık görüntü farkı |
| `sahipsiz` | "Kayıtsız iş var mı?" | commit'lenmemiş dosyalar × maddeler × katalog |
| `fikirler` | "Bekleyen fikir var mı?", "X fikri ne oldu?" | `fikirler/` durumları, eksik kanıt |
| `nedir <terim>` | "Şerit ne demek?", "K1 neydi?" | sözlük (§23) |
| `nasil <eylem>` | "Testleri nasıl çalıştırırım?", "Sunucu nasıl yeniden başlar?" | tarif (§23) |
| `etki <dosya / ID>` | "Bu dosyayı değiştirirsem ne etkilenir?" | kod haritası + maddeler + taban (§23) |
| `benzer <metin>` | "Bunu daha önce yaptık mı?" | maddeler, planlar, kararlar, fikirler, BEYİN (fikir hattının iç taraması bunu kullanır) |
| `varsayimlar` | "Açık varsayımlar neler?" | `_durum/varsayimlar.json`: açık olanlar en eski önce, ≤ 1 KB (F-0047) |

### 8.2 "En son nerede kaldık?"

1. Son olayı, son commit'i ve commit'lenmemiş dosyaları bulur; bunları iş klasörü ve katalog üzerinden maddeye bağlar.
2. Maddenin kapanıp kapanmadığını denetler: `[x]` ve kanıt var mı; doğrulama komutu varsa yeniden çalıştırır.
3. **Kapanmadıysa** şunları verir: yeri (Kategori › Alan › 1 › 1b), kalan alt maddeler, kabul ölçütü, son yapılan, dosyalar ve bağlı
   plan bölümü. Maddeyi `[/]` yapar ve imlece alır.
4. **Kapandıysa** sıradaki maddeyi verir.
5. Kanıtsız `[x]`, sahipsiz değişiklik ya da geçmeyen doğrulama varsa sorun kaydı önerir.

```
Son iş: BE-API-3a "Kayıt ucu sunucuya" (Backend › API › 3 › 3a) — KAPANMADI
- son olay 27.11 16:40 basla · son commit 4f2a1c0 (3a) · commit'lenmemiş: src/sunucu/api.py
- kalan: 3a-2 eski yol kapalıyken canlı doğrulama (kabul: 10/10 kayıt)
- dosyalar: gecici/BE-API-3a/ (4 dosya) · plan: [[BE-API-3-tasima#Geçiş]]
Sıradaki adım: 3a-2.
```

### 8.3 Soru süzgeci ve karar hafızası

Claude kişiye soru sormadan önce soruyu süzgece verir:
`yh sor --kisiye "<soru>" --dugum <ID> --secenek a|b --oneri a`

- **CEVAP:** bir önceki karar (`kararlar/K-NNNN`, ADR, ayar) soruyu kapsıyorsa kaynağıyla cevap döner; kişiye sorulmaz.
- **OTONOM:** soru `otonom_kapsam` içindeyse karar verilir, günlüğe "operatör kararı" diye yazılır ve haftalık raporda görünür.
- **SOR:** `her_zaman_sor` listesindeyse, kapsam dışındaysa ya da geri dönüşü zorsa soru listeye girer:
  - biçim: tek cümle soru, neyi beklettiği, en çok 3 seçenek (önerilen önde, gerekçesiyle);
  - madde `[?]` olur, iş başka maddeyle sürer.
  - seçenekler bu sorunun gerçek cevaplarıdır; "Şimdi yap / Bekle / İptal" kalıbı reddedilir. Yeni soru maddenin eski
    seçeneklerini siler. Kapı sorusu (kişi / korunan yol / kişi kategorisi) seçeneklerini maddenin konusu, kabulü ve kapı
    nedeninden kurar; onay olmayan seçenek "Bekle" / "Hayır" ile başlar (MOT-HRT-28b).
- **Panelden cevap:** harita panelinde soru Claude sohbetindeki gibi gelir: soru, altında A / B / C seçenek (önerilen önde,
  etiketli), en altta "Diğer" (kişi kendi cevabını yazar). Tıklanan soru hemen listeden düşer. Maddeyi açmayan cevap ("Bekle",
  "Hayır") karar olur, madde `[?]` kalır ama soru "Senden beklenen" sayısından çıkar, "Cevapladıkların" listesine geçer; oradan
  cevap değiştirilebilir. Aynı maddeye yeni soru gelince yeniden sayılır (MOT-HRT-28a).
- **Vekil (F-0084):** kişi ayarı `~/.yolharitasi/kisi.toml` `[vekil] acik = true` (`yh vekil ac`, makine başına; depo tek başına
  açamaz). Yeni kritik olmayan soru süzgeçte, kutuda bekleyen soru sürücünün her madde seçiminde ve limit bekleyişinde önerilen
  seçenekle cevaplanır (`vekil.py`, `yh vekil`; model çağrılmaz, karar `kaynak: vekil`). Kişiye kalır: amaç / kapsam, para /
  hesap / yayın, gizli bilgi, silme, kişi ve korunan yol kapısı, korunan dosyayı anan soru (S-0247), izin denetiminin durdurduğu iş, "ben yaparım" cevabı, hat
  aşaması onayı, vekilin bir kez cevaplayıp yeniden gelen sorusu. Ekip kipinde soruyu soran makine, işaretsizse ana cevaplar.
- **Soru turu:** bekleyen sorular alana göre gruplanır ve tek seferde sorulur. Oturum başında ya da kişi "benden ne bekliyorsun?"
  deyince gelir.
- **Karar hafızası:** her cevap `kararlar/K-NNNN.md` olur; içinde soru, cevap, tarih ve kapsam (madde / alan / proje / bütün
  projeler) yazar. Aynı kapsamdaki benzer soru bir daha gelmez. Kapsam "bütün projeler" ise karar BEYİN `Kullanici/` notlarına da
  yazılır.

## 9. Sonraki adım kararı (`yh devir`)

Bir iş bitince ya da oturum kapanırken Claude `yh devir` çalıştırır ve çıktıyı **olduğu gibi** cevabın sonuna koyar. Kartı kod
üretir; Claude düşünüp yazmaz. Bu yüzden kart her seferinde aynı biçimde gelir ve ucuzdur. Kart `_durum/devir.md`'ye de yazılır:
sohbet kaybolsa bile `/yh` aynı yerden sürer.

```
SONRAKİ ADIM ─────────────────────────────────────────────────
Proje   ÖRNEK · %34 (120 / 352) · M1 %80 · bitiş ~9 hafta (olası 7–12)
Biten   BE-API-3a Kayıt ucu sunucuya · kanıt 4f2a1c0, test 12/12
Sırada  BE-API-3b Eski yolu kapat · Backend › API › 3 › 3b
        neden: 7 işin önünü açıyor, bağımlılığı bitti
Sohbet  YENİ · bağlam %62 dolu
Model   Opus 5.5 · high · canlı ses yolu, geri dönüşü zor
Senden  hiçbir şey
Yaz     /yh BE-API-3b
──────────────────────────────────────────────────────────────
```

Eski "SONRAKİ OTURUM" bloğuna göre farklar:
- **Proje satırı:** ilerleme, kilometre taşı ve bitiş tahmini.
- **Biten satırı:** kanıtıyla.
- **Neden satırı:** sıradaki işin neden seçildiği.
- **Senden satırı:** kişinin tek bakışta göreceği yapılacak iş.
- **Yaz satırı:** uzun prompt yerine tam komut `/yh <ID>`; kart başka projede okunuyorsa `/yh <proje>:<ID>` (EKL-KUR-3e). Bağlam maddede durduğu için kopyalanacak metin yok, boşluk doldurma yok.

**Karar kuralları** (kodda; ayarla değiştirilebilir):

- **Sohbet YENİ olur:**
  - bağlam ≥ %50 (Stop kancası konuşma dosyasının boyutundan tahmin eder);
  - sıradaki madde başka alanda ya da kategoride;
  - model değişiyor;
  - bir kilometre taşı bitti;
  - oturumda açılan sorunun çözümü başka alanda.

  Bunların hiçbiri yoksa **AYNI** olur ve Yaz satırına "devam" yazılır.
- **Model ve efor** şu sırayla aranır: maddenin `efor`'u → alanın → kategorinin `[efor]` ayarı → şablondaki kural tablosu:
  - **Opus · high:** donanım / cihaz, protokol, tersine mühendislik, kalibrasyon / matematik, mimari, güvenlik, zor hata ayıklama,
    geri dönüşü zor iş;
  - **Opus · xhigh:** çok belirsiz araştırma, kritik karar;
  - **Sonnet · medium:** plana göre kod, test, yeniden düzenleme, arayüz ayarı;
  - **Sonnet · low:** belge, defter, küçük düzeltme;
  - **yükseltme:** aynı maddede önceki deneme sorunla bittiyse bir kademe yukarı; `boyut:: L` en az Opus · high olur.
- **Kademe ayarı** (K-0175; `.yolharitasi.toml` `[efor]`, yoksa yukarıdaki bugünkü değerler): koşucunun tekrar denemesi (+1), madde
  `efor` doğrulaması ve kart aynı ayardan okunur.
  - `kademeler`: ucuzdan pahalıya `model-efor` listesi, örn. `["sonnet-low", "sonnet-medium", "opus-high", "opus-xhigh"]`; tekrar
    denemede listede bir sonrakine çıkılır, en üstte kalır;
  - `modeller`: model adının kartta görünen adı, örn. `sonnet = "Sonnet 5.5"`;
  - `varsayilan`: kural bulunmazsa kademe (bugün `sonnet-medium`); `kademeler` içinde olmalı;
  - `boyut_l`: `boyut:: L` maddenin en az bu kademe olur (bugün `opus-high`); `kademeler` içinde olmalı.
  Geçersiz ayar anlaşılır hatayla yüklenmez; ayarı silmek bugünkü kademelere döner.
- **Senden:** bekleyen soru sayısı ve ilk soru, kişinin eli gereken iş (fiziksel / §8), kişinin "ben koşarım" dediği
  açık iş (koşulacak komutla), onay bekleyen yayın, onay bekleyen fikir
  yerleşimi. Hiçbiri yoksa "hiçbir şey".
- **Not (isteğe bağlı, tek satır):** sağlıkta en önemli uyarı, ör. "2 biten madde yeniden doğrulanmalı (etki)". Yalnız uyarı varsa
  çıkar; fikir eklendiyse yerine `Eklenen` satırı gelir (§21.6).
- **Yaz:**
  - varsayılan `/yh`;
  - soru turu gerekiyorsa `/yh sorular`;
  - kişi sıradışı bir madde istiyorsa `/yh <ID>`.
- **Model seçimini de otomatikleştirmek (Y4'te denenecek, doğrulanmadı):**
  - komut dosyasının ön bilgisindeki `model` alanıyla `/yh` (Sonnet) ve `/yh-agir` (Opus) gibi iki komut yapılır;
  - çalışırsa kartta "Yaz /yh-agir" yazar ve kişi modeli elle seçmez;
  - efor komutla verilemiyorsa kartta yazılı kalır.

## 10. Dosya yeri: tek karar noktası

Yeri `yh` söyler. Kural yalnız ayarın `[dosya]` ve `[bilgi]` bölümlerinde durur. Oturum kural okumaz, komut çağırır.

| Tür | Nerede | Kim açar |
|---|---|---|
| Bilgi: plan, sorun, karar, rapor, fikir | kasada, ayardaki klasör; ön bilgide `dugum: ID` (fikirde `F-NNNN`) | `yh plan / sorun / karar / rapor <ID>`, `yh fikir` |
| Geçici | `80-gecici/<ID>/` | `yh yer gecici <ID>` (yolu basar) |
| Araştırma (fikir) | `80-gecici/<F-ID>/`: indirilen her depo kendi boş klasöründe (`depolar/<sahip>__<ad>/`), tersine mühendislik çıktısı `re/`; indirilen kod çalıştırılmaz ve kurulmaz, Python ile okunacaksa `-I` | `yh yer arastirma <F-ID> [depo]` |
| Vendor ("uyarla") | ayardaki `vendor` klasörü; kaynak `sahip/ad@sha`, lisans + NOTICE katalogda | `yh yayinla --tur vendor <F-ID>` |
| İş / girdi | `10-projeler/<kod>/is/<ajan>/<ID>/` | `yh yer is <ID>` |
| İndirilen (başlangıç hattı) | `10-projeler/<kod>/indirilen/<ID>/`: onaylı her indirme kendi boş klasöründe, kalıcı (çöp değil); indirilen kod çalıştırılmaz | `yh yer indirme <ID>`, kayıt `yh hat indirme kaydet` |
| Çıktı | `20-ciktilar/<tür>/<proje>/<proje>_<ad>_vNNN` + `.kayit.json` | `yh yayinla <dosya> <ID> --tur …` (üstüne yazmaz) |

- **Her dosyanın sahibi bir madde:** katalogda `gorev` = kimlik. `goster` maddenin dosyalarını tek sorguyla listeler.
- **Çöp:** madde kapanınca `80-gecici/<ID>` çöpe aday olur (30 gün).
- **Sahipsiz dosya ve sahipsiz değişiklik** sağlık denetiminde çıkar.
- **Yayın onayı:** para, fiziksel iş ve dış paylaşım türleri her zaman kişiye sorulur.
- **Ortak kök:** bütün projeler ayarda verilen tek kök altında (`<kök>\<kod>\`), tek katalogla. "Dosya nerede" sorusu projeler arası cevaplanır.
- **Motor:** projenin kendi dosya motoru varsa ayardaki adaptörle (`python -m <paket>.dosya`) çağrılır, proje kodu değişmez. Başka
  projeler yerleşik modülü kullanır (`sqlite3` + `hashlib`).

## 11. Görünüm: projeyi baştan sona görmek

### 11.1 `Roadmap` notu: kitabın "içindekiler"i (kişi isteği 2026-11-26)

Kasanın girişi tek bir nottur: `yol-haritasi/Roadmap.md`. "Nerede kaldık?" denince bu not açılır. Bütün proje kitabın içindekiler
sayfası gibi görünür: Kategori › Alan › 1 › 1a. Her satır maddenin kendisine bağlantıdır (tıklanınca o madde açılır). Satırın sonundaki
`· sıra 37` sayfa numarası gibidir: iş sırasını gösterir. Notu kod üretir (`<!-- yh:roadmap -->` bloğu), her durum değişikliğinde
yenilenir. Asıl kaynak alan notlarıdır; Roadmap elle düzenlenmez.

**İşaretler** (notun başında açıklamasıyla durur):

| Görünüm | Anlamı |
|---|---|
| ~~1a Kartın üstünde ajanın adı~~ | bitti: üstü çizili, kitapta okunmuş sayfa |
| -- 1b Kartın üstünde ajan görseli · sıra 3 | yarım: başlandı ama bitmedi; sırasını korur |
| ★ 4 Ajan kartında sesli durum · sıra 12 | yeni eklendi (son 7 gün, henüz başlanmadı); sıraya girdi |
| ▶ 2 Kartlar tıklanabilir · sıra 1 | **şimdi**: kaldığımız yer, sıradaki iş |
| ❓ 2a "İşi durdur" düğmesi | senin kararını bekliyor |
| ⛔ 3 Canlı ajan sayacı · sıra — | engelli (sorun var, notuna bağlı) |
| 5 Ajan arama kutusu · sıra 18 | bekliyor (işaretsiz) |

Bir üst madde ya da alan, altındakilerin hepsi bitince çizilir. Altında yarım madde varsa başına `--` gelir.

**Notun üst kısmı (pano):**
- tek satır durum: "%34 bitti · M1 %80 · bitiş ~9 hafta";
- kilometre taşları (bitti olan çizili);
- ▶ şimdi ve sıradaki 3 iş;
- bekleyen sorular ve açık sorunlar;
- bitiş tahmini (en iyi / olası / kötü).

Biten alanlar arşive indiğinde (§23.4) Roadmap'ta tek çizili satır olarak kalır; içindekiler kısalmaz, yalnız sıkışır.

### 11.2 "Nerede kaldık?"

1. `yh sor kaldigimiz_yer` çalışır (§8.2) ve cevabı sohbete yazar.
2. Harita panelini (yoksa `Harita.html`) açar.
3. ▶ işaretli satır kaldığımız yerdir.

Aynı şey otomatik olarak da olur:
- **Oturum açılınca:** SessionStart kancası kaldığımız yeri kişiye kısa bir mesajla gösterir (kancanın `systemMessage` alanı) ve
  Claude'a bağlam olarak verir.
- **İlk cevap:** Claude ilk cevabında bunu tek satırla söyler.

### 11.3 Soy ağacı görünümü

> **F-0019 (2026-11-28):** Obsidian kalktı; K-0071'in "Obsidian isteğe bağlı" kısmının yerine geçer. Ana harita VS Code paneli
> (yedek: tarayıcıda `Harita.html`). Not okuma, `[[bağ]]` gezintisi, geri bağlantı, not araması, canlı adımlar ve BEYİN'in salt
> okuma görünümü panelde durur. `yh-agac` eklentisi, `Harita.canvas` ve `obsidian://` açma depodan silinir. Notlar düz md
> kalır; Obsidian'da açmak isteyen kişi kasayı kendi açar, motor buna dokunmaz.
>
> **Kokpit canlı bandı (MOT-HRT-28c):** kokpitin en üstünde çalışan ajanın işi, modeli, süresi, adım sayısı ve son altı adımı
> durur; eklenti `kos_canli.json` ve `CANLI.md` değişince yalnız bandı yeniler (yazılan cevap silinmez). Koşu durunca son çıkış
> nedeni görünür.
>
> **Metro ağacı ve paneller (MOT-HRT-29):** yol haritası kademeli açılır: ana dallar tek hatta; ana dala tıklayınca altında alt
> dalları, alt dala tıklayınca maddeleri çıkar; her satır yatay kayar, aynı istasyona yeniden tıklamak kapatır. Maddeye
> tıklayınca açıklaması (ne bekleniyor, kanıt, alt adımlar, bağlı kayıtlar) Ayrıntı panelinde, o gizliyse metro'nun altında
> açılır. Kokpitin her bölümü bir paneldir: başlığından basılı tutup sürüklenir, sağ alt köşesinden boyutlanır, × ile gizlenir,
> "Paneller" menüsünden geri açılır ya da düzen sıfırlanır. Düzen VS Code çalışma alanında saklanır (tarayıcıda yerel depo).

Soy ağacı harita panelinde çizilir: en üstte Roadmap, altında kategoriler, alanlar, istenirse maddeler; kardeşler yan yana, üst
kutu çocuklarının ortasında. Kutu rengi durumu gösterir: yeşil bitti, sarı yarım, mavi şimdi, mor karar, kırmızı engelli. Her kutu
ilgili notu panelde açar. Roadmap notunun başında ayrıca küçük bir Mermaid `flowchart TD` ağacı (yalnız kategoriler ve kilometre
taşları) durur.

**Bitiş (`Bitiş.md`):** Mermaid `gantt` çizimi. Bugünden son kilometre taşına kadar kalan alanlar, tahmini süre ve bağımlılık
sırasıyla çizilir.
- **Tahmin:** `boyut` S / M / L = 1 / 2 / 4 oturum varsayılır; olay günlüğündeki gerçek hızla düzeltilir. İlk haftalarda güven
  düşüktür ve bu dosyada açıkça yazar.

**Hazır işler / engelliler / kişi bekleyenler** panelde ve `yh sira` çıktısında görünür.

### 11.4 Diğer görünümler ve üretilen dosyalar

- **Panel:** kategori başına renk, sorunlar kırmızı; seçili maddenin komşuları (bağ ve geri bağlantı) yan çekmecede.

**Üretilen dosyalar yalnız şunlar:**
- `Roadmap.md` (pano + içindekiler);
- `SIMDI.md`, `Bitiş.md`;
- `00 Proje Tanıtımı.md`;
- `_durum/devir.md`;
- `_durum/harita.json` (F-0012 harita verisi: pano; `yh uret` yeniler, okuma kipinde yazılmaz, git dışı).

`_durum/olaylar.jsonl` üretilmez, eklenir. Dizinler önbellektedir (§23.5). Ayrı bir SIRA.md yok: sıra, Roadmap'taki `sıra N`
numaralarında ve Tasks sorgularında görünür.

## 12. CLAUDE.md ↔ skill sözleşmesi (kişi kararı 2026-11-26)

Kişinin kararı: "CLAUDE.md'de olması gerekenler kalır, skill gerektiğinde okur; çift okuma olmayacak şekilde ayarlanır."

1. **CLAUDE.md her oturumda zaten bağlamda.** Bu yüzden skill CLAUDE.md'yi hiç okumaz ve oradaki kuralları tekrar etmez; ayarda
   kimlikleriyle anar: `her_zaman_sor = ["§8", …]`. Tek istisna kurulumdur: yeni projenin kuralları bir kez okunur, bulunan
   komutlar tarife geçer (§22, §23).
2. **Her kuralın tek bir evi var:**

| Konu | Evi | Öteki tarafta |
|---|---|---|
| İnsan onayı (§8), gizli dosyalar, push, güvenlik | CLAUDE.md | ayarda kimlik |
| Bilgi önceliği / kaynak sırası | CLAUDE.md (sıradaki iş için tek satır `yh`) | — |
| Faz akışı, proje yolları, depoya özel teknik tuzaklar | CLAUDE.md | — |
| Sıradaki iş, kaldığımız yer, sorun akışı | skill | CLAUDE.md'de tek satır |
| Sonraki oturum kartı ve kuralları | skill (`yh devir`) | CLAUDE.md'de tek satır |
| Dosya yeri ve adı | skill + ayar | CLAUDE.md'de tek satır |
| Model / efor tablosu | ayar `[efor]` | — |
| Korunan yollar | projenin kodu (örn. `CORE_PATHS`) | ayarda kaynağı |

3. **CLAUDE.md'deki `yh` bloğu** işaretlidir ve en çok 6 satırdır. Aşağıdakini `yh init` önerir:

   ```
   <!-- yh:basla -->
   ## Yol haritası (yh)
   - Sıradaki iş / kaldığımız yer / sonraki oturum / dosya yeri: `/yh` ve `yh` komutları; ayrıntı skill'de, burada tekrar edilmez.
   - Oturum sonunda `yh devir` kartı olduğu gibi konur.
   <!-- yh:bitir -->
   ```

4. **`yh uyarla`** CLAUDE.md'deki işlem bölümlerini skill'e ya da ayara taşıyan farkı hazırlar (örnek: defter işlemleri, SONRAKİ OTURUM
   bölümü, dosya yerleri, açılış listesinin ilgili kısmı). CLAUDE.md değişikliği kişiye fark olarak gösterilir, onayla
   uygulanır.
5. **`yh saglik --cift`** aynı kuralın CLAUDE.md, SKILL.md, reference ve ayarda iki kez yazıldığını yakalar (başlık + anahtar sözcük)
   ve hangisinin kalacağını önerir.
6. **SKILL.md kısa tutulur:** ayrıntı `reference/` altındadır ve yalnız o konu gerekince okunur.
7. **Kanca çıktıları kısadır:** SessionStart en çok 3 satır basar. Kancalar CLAUDE.md'deki bilgiyi yinelemez.

## 13. Var olan kayıtlarla ilişki (yarım proje)

| Kayıt | Bundan sonra |
|---|---|
| vizyon yol haritası dosyası (örn. `FINAL_ROADMAP.md`) | vizyon başvurusu; başlanmamış bölümleri havuzda madde olur |
| faz durum dosyası (örn. `PHASE_STATE.yaml`) | donar, `next_phase` yol haritasını gösterir |
| ilerleme / istek defteri (örn. `PROGRESS.md`) | kişinin defteri olarak kalır (başka araç okuyorsa biçimi değişmez); satır madde kimliğini anar |
| `docs/plans/*.md` | ayrıntı belgesi, silinmez; maddeler § ile bağlanır; yeni planlar `yh plan` ile açılır, kutucuk tutmaz |
| geliştirme istek kutusu (örn. `docs/dev-inbox/`) | istek ("kendini geliştir") fikir hattına girer: `yh fikir --kaynak <istek kimliği>` (§21; geliştirme döngüsünün davranışı değişeceği için bağlantı ayrı onayla) |
| tersine mühendislik araçları (REA, Ghidra; kuruluysa) | tersine mühendislik önerisinin araçları (`[tersine]` ayarı) |
| BEYİN `Araclar/` (varsa), projenin önceki araştırma notları | fikir hattının iç taramasında önceki araştırmalar; aynı araştırma yeniden yapılmaz |
| operatör zinciri (varsa) | kademe 3'te imleçten beslenir |

## 14. Sürdürülebilirlik ve çok proje

**Baştan (Y1–Y4):**
- `init` ve şablonlar; güvenlik kapıları ayarda;
- otomatik kabul (`dogrulama` komutu, kategori bitti tanımı, commit kanıtını `git` ile doğrulama);
- biçim sürümü ve `goc`;
- kancalar;
- ders bağlantısı: `basla` proje hafızası ve (bağlıysa) BEYİN'den ilgili en çok 3 dersi `goster` çıktısına koyar, sorun kapanınca
  `yh ders ekle` projenin hafızasına yazar;
- `saglik`: uzun süredir yarım kalan `[/]`, uzun bekleyen `[?]`, kanıtsız `[x]`, kaynak kayması (bağlı plan bölümü sonradan değişti),
  8 KB üstü alan, kırık bağlantı, çift kural.

**Kalıcılık (pilot-2 sonrası):**
- karar notları;
- sıra günlüğü (her yer değişikliği nedeniyle);
- anlık görüntü ve fark;
- arşiv: biten alan tek satıra iner;
- haftalık rapor: biten, engellenen, otonom kararlar, hız, bitiş tahmini.

**Çok proje (ikinci projeyle):**
- proje kaydı `~/.yolharitasi/projeler.toml` ve `yh portfoy` (her projenin imleç satırı);
- bütün projeler için tek soru listesi;
- projeler arası bağımlılık (`ikinci:ALAN-2`, salt okunur);
- BEYİN kasasında portföy notu (`obsidian://` bağlantılarıyla).

**Motorlar (F-0062):** sürücü proje başka depoları motor olarak kullanır; liste sürücü ayarında `[[motor]] ad / kok / takma`
(K-0279; yh yalnız bu listedeki projenin harita kasasına yazar, K-0283).
- `yh proje liste`: her motorun kurulu olup olmadığı, yüzdesi, imleci, yarım işi, açık sorusu; hiçbir motora yazmaz.
- `yh proje tara [klasör] [--json]`: klasörün (yoksa sürücünün üst klasörü) her alt klasörü için git / CLAUDE.md / yh
  durumu ve listede olup olmadığı; hiçbir yere yazmaz.
- `yh proje ekle <yol> [--ad …] [--takma …]`: sürücü ayarına `[[motor]]` kaydı; motorun klasörüne dokunmaz. Hangi
  klasörün ekleneceği kişinin seçimi.
- Hedefe yönlendirme: skill ve `/yh`, `/yh-fikir` önce `yh proje coz "<metin>"` der. `hedef:` → fikir `yh fikir "…" --motor <ad>`
  ile, madde `yh --kok <hedef> ekle` ile hedefin haritasına açılır; geliştirme hedefin kendi kurallarıyla yürür. Sürücünün
  haritası değişmez; yalnız olay günlüğüne `motor_fikir` düşer, devir kartında "Motorlara açılan" satırı olur. Hedef kartta
  `geldigi: <sürücü>`.
- Hedefte yh kurulu değilse hiçbir şey yazılmaz, `/yh-kur` önerilir. Birden çok motor geçiyorsa kişiye seçenekli soru.

**Sonra:**
- isteğe bağlı GitHub Issues eşleme;
- sesli arayüzlü projede sesle "sıradaki iş ne".

## 15. Araştırma özeti (2026-11-26) ve neden kendi motorumuz

| Proje | Alınan fikir | Neden doğrudan kullanılmıyor |
|---|---|---|
| [beads](https://github.com/steveyegge/beads) | `ready` (engelsiz iş), işi üstlenme, `prime` (kısa bağlam), kapanmış işi sıkıştırma, iş sırasında bulunan işi bağlama | Dolt veritabanı (Markdown değil), dış ikili program, hızlı değişiyor |
| [Backlog.md](https://github.com/MrLesk/Backlog.md) | varsayılan bitti tanımı; "bir iş = bir bağlam penceresi"; uygulamadan önce plan; karar klasörü | npm kurulumu, MCP her turda jeton yer, kategori ağacı yok |
| [Task Master](https://glama.ai/mcp/servers/eyaltoledano/claude-task-master/tools/next_task) | karmaşıklıkla bölme kararı (`boyut`), bağımlılık doğrulama | model API'si (para), `tasks.json` |
| [Obsidian Tasks](https://publish.obsidian.md/tasks/Getting+Started/Task+Dependencies) | **madde biçimi** (`id` / `dependsOn`, `is not blocked`) | — (eklenti isteğe bağlı) |
| [Task Flow](https://community.obsidian.md/plugins/task-flow) · [Task ID Audit](https://community.obsidian.md/plugins/task-id-audit) | bağımlılık grafiği; çift kimlik, kayıp hedef, döngü denetimi | eklenti (isteğe bağlı) |
| [Basic Memory](https://pypi.org/project/basic-memory/) | Markdown üstünde SQLite dizini | MCP, başka şema |
| [organize](https://github.com/tfeldmann/organize) | kurallı dosya yeri, taşımadan önce deneme (`--sim`) | işe bağlı katalog yok |
| [claude-mem](https://www.mintlify.com/thedotmack/claude-mem) | açılışta kısa özet | her araç çağrısında arka plan işçisi |

**Neden kendi motorumuz?** Hazır araçların hiçbiri kategori ağacını, dosya kataloğunu, soru süzgecini ve sonraki adım kartını birlikte
vermiyor. Bunlar yine yazılmak zorunda kalacağı için hazır araç benimsemek kısaltmıyor. Kısa yol bu yüzden üç şey: standart biçim
(Tasks), kod sorgusu (model yok) ve eklentisiz çalışma.

## 16. Kurulum adımları

| Adım | Nerede | İş | Kabul |
|---|---|---|---|
| **Y1** | bu depo | Motor çekirdeği: ayrıştırıcı (Tasks biçimi, §4), ağ + döngü, sıralama (§5), imleç, `basla` / `bitti` (kanıt + doğrulama), `iptal`, `ekle` (`--bulundu`), `sorun` akışı (§7), `init` + `yazilim` şablonu, kapılar, biçim sürümü, olay günlüğü, `dogrula`, `uret` içinde yalnız `SIMDI.md`. CLI `python -m yolharitasi`. Motorun kendi haritası (Y2–Y8 maddeleri) | testler (örnek kasa, Türkçe adlar): biçim, döngü, sıralama kuralları, kanıtsız ya da doğrulaması geçmeyen `bitti` reddi, sorun → çözüm → geri açma, korunan yol / kişi kategorisi seçilmez; `ruff` + `mypy` temiz; LF; motorun kendi haritasında `yh dogrula` temiz |
| **Y2** | bu depo | Beyin + devir + dosya + fikir hattı: `sor` (13 niyet; `nedir` / `nasil` Y3'te, `etki` Y4'te: toplam 16), süzgeç + karar notları, küçük / yapısal yeniden planlama, `devir` kartı + kurallar (§9), `yer` / `yayinla` + katalog (yerleşik), proje dosya adaptörü arayüzü, `plan` / `karar` / `rapor`, `fikir` (§21: kart, merdiven alanları, `dogrula` + GitHub doğrulaması, `yerlestir`) | her niyet, kart kuralı ve fikir aşaması için test; uydurma depo adı `dogrula`da yakalanır; kart Y1'deki gerçek olaylardan üretilir |
| **Y3** | bu depo | Bilgi katmanı + görünüm. Katman (§23.1): profil, belge dizini, sözlük, tarif, ders bağları, oturum maliyeti; `nedir` / `nasil` niyetleri. Görünüm: `Roadmap.md` (içindekiler + işaretler + pano, §11.1), `Bitiş.md` (gantt), `Harita.canvas` soy ağacı yerleşimi (§11.3), grafik renkleri, tahmin, `00 Proje Tanıtımı.md`, Obsidian'ı açma (§11.2) | dizinler karmayla yalnız değişeni yeniler (test); tanıtım ≤ 3 KB; Roadmap işaretleri her durum için test; Canvas'ta üst kutu çocuklarının ortasında (test); örnek kasa Obsidian'da açılır (kişinin gözü) |
| **Y4** | bu depo | Eklenti: SKILL.md + reference + `/yh` (+ `/yh-agir` denemesi) + kancalar; `saglik`, `uyarla`; `yh-kur` skill'i + `kur --kesif` (§22). Keşif katmanı ilk kez kurar: kod haritası (stdlib asgari; sıcak noktalar git geçmişinden), taban (testler kişi onayıyla bir kez), `etki` niyeti | kurulum kişinin onayıyla; iki gerçek oturum `/yh` ile madde kapattı; keşif ilk pilotta salt okuma çalıştı, projeye hiçbir dosya yazmadı (önbellek kullanıcı klasöründe) |
| **Y5** | pilot proje | `.yolharitasi.toml`, `yh init` (kasa `docs/`). İçe aktarma iki parça: önce pilotun öncelikli alanları ayrıntılı (kişinin seçtiği taşıma işinin envanteri, açıkları ve taşıma listesi), ardından kalan her şey (Y7'nin içe aktarma kısmı; v2.3) | her açık satır bir maddede (`yh kapsam` boş); kişi kararı gerekenler `[?]`; Roadmap Obsidian'da açılıyor; "Nerede kaldık?" ▶ satırını gösteriyor |
| **Y6** | pilot proje | CLAUDE.md ↔ skill uyarlaması (§12), açılışın yeniden ölçülmesi | §17 ölçütleri |
| **Y7** | pilot proje | İlk 30 maddenin kişiyle gözden geçirilmesi, `anlik "onay"`; iki hafta kullanım ve §17 ölçümleri (içe aktarma v2.3'te Y5'e geçti) | kişi onayı; §17 ölçütleri |
| **Y8** | — | Ayrı onayla: kademe 2–3 sürücüler; pilotun geliştirme istek kutusu → fikir hattı bağlantısı | — |
| **Y9** | bu depo + ikinci proje | Herkese açık sürüm (§22.6: README TR / EN, "Claude için kurulum", lisans, bağlayıcılar varsayılan kapalı) + ikinci proje **"projeme kur" akışıyla** kurulur (akışın gerçek sınavı) | kurulum planı kişi onayından önce hiçbir dosya yazmadı; `yh kapsam` boş; push kişinin |

Y1'den itibaren bu depo kendi yöntemiyle ilerler: her oturum sonunda motorun kendi haritasından `devir` kartı üretilir (Y2'ye kadar
basit sürümü).

## 17. Pilot ölçütleri

1. **Oturum açılışında okunan bayt:** ilk ölçümden en az %35 düşer (pilot hedefi: 40 KB → ≤ 25 KB; CLAUDE.md uyarlaması + `yh sor` ≤ 1 KB).
2. **Kayıp iş 0:** `yh kapsam` boş. **Kanıtsız `[x]` 0.**
3. **Sorun akışı:** en az 3 gerçek sorun "yeniden sırala → çöz → geri aç" akışından geçer.
4. **Kartlar:** Yaz satırı kartların ≥ %90'ında yalnız `/yh` (ya da "devam"). Kişinin boşluk doldurması 0.
5. **Sorular:** her soru seçenekli ve önerili gelir; aynı soru ikinci kez sorulmaz.
6. **Kişinin gözü:** kişi panodan "ne zaman biter, şu an ne yapılıyor, neden" sorularını cevaplayabiliyor.

## 18. Riskler

- **İki yerde durum** (planda kutucuk, haritada başka): durum yalnız haritada tutulur; `kapsam` ve `saglik` yakalar.
- **Aşırı parçalama:** yaprak = bir oturum; alan notu ≤ 8 KB.
- **Kişi biçimi bozar:** denetim bildirir, sessizce düzeltmez.
- **Aynı anda iki yazıcı:** araç kilit dosyası alır, yazmadan önce yeniden okur.
- **CRLF:** motor LF yazar; `.gitattributes` ile sabit.
- **Bağlam tahmini yanlış** (konuşma dosyası boyutu ≠ gerçek bağlam): eşik ayarda; pilotta ölçülür.
- **Paralel koşuda birleşim çakışması** (F-0052): iş ağaçları ayrı dalda koşar; çakışma `merge --abort` ile geri döner, dal korunur, iş seri yeniden yürür. Doğrulama kırılırsa birleşim `revert -m 1` ile geri alınır (geçmiş silinmez). Zorla silme / reset yok.
- **Tahmin güveni:** ilk haftalarda düşük; Bitiş görünümü bunu açıkça yazar.

## 19. Kararlar (kişi, 2026-11-26)

1. Motor ayrı depoda: `C:\Projeler\yol-haritasi`, eklenti olarak kurulur.
2. Soru süzgeci `otonom_kapsam` içinde karar verebilir; `her_zaman_sor` listesi her zaman kişiye gelir; her karar raporda görünür.
3. CLAUDE.md ve skill ortak çalışır, birbirine uyarlanır, çift okuma yok (§12).
4. Önerilen varsayılanlar kabul:
   - Obsidian kasası `docs/` (pilot);
   - ilk hafta yalnız `/yh`;
   - biten işler alan / madde düzeyinde tek satır;
   - dar pilot (Backend + Ses + UI mikrofon) → v2.3'te değişti: önce bu alanlar ayrıntılı, ardından her şey sıraya girer (kişi:
     "her şey bir sıralamaya konacak");
   - ikinci proje (3B / donanım);
   - madde biçimi Obsidian Tasks standardı;
   - pilotta projenin kendi dosya adaptörü.
5. Kişiye ayrıca sorulacaklar (sırası gelince): eklenti kurulumu (Y4), Obsidian eklentileri (Tasks / Task Flow, isteğe bağlı),
   CLAUDE.md farkı (Y6), commit / push (her seferinde); Ponytail eklentisi uygulamaya eşlik etsin mi (§21.8, kurulum); herkese açık
   sürümün dili (TR / EN / ikisi) ve lisansı (öneri MIT) (Y9); her tersine mühendislik incelemesi (§21.5).
6. Fikir hattı ve başka projeye kurulum (kişi isteği 2026-11-26): §21, §22. Yarım kalmış projelerde de çalışır; ilk pilot yarım bir yazılım projesi.

## 20. v1 → v2 değişikliği

- **Çıkanlar:**
  - kendi `bag::` alanı (yerine Tasks `dependsOn`);
  - üretilen `SIRA.md` ve `ROADMAP.md` (yerine Tasks sorguları ve pano);
  - iki ayrı Y tablosu (yerine tek tablo).
- **Eklenenler:**
  - kilometre taşları ve `Bitiş.md` zaman çizelgesi;
  - `yh devir` kartı ve karar kuralları;
  - `/yh` tek giriş (uzun prompt yok);
  - büyük ya da riskli işte önce plan;
  - `--bulundu` (iş sırasında bulunan iş);
  - CLAUDE.md ↔ skill sözleşmesi (§12).
- **Taşınan:** tasarım pilot projenin deposundan bu depoya.
- **v2.1 (aynı gün):** §21 fikir hattı (Ponytail merdiveninin fikir düzeyine uyarlaması, en az 2 depo, tersine mühendislik önerisi,
  kanıt kartı, yerleştirme) ve §22 başka projeye kurulum / yarım projeler / herkese açık sürüm. Y2, Y4 genişledi; Y9 eklendi.
- **v2.2 (aynı gün):** §23 bilgi katmanı ve otomasyonlar arası bağlar (fikir ↔ dosya dahil), ilke 9 "tek omurga", üç yeni niyet
  (`nedir`, `nasil`, `etki`), `--cozum fikir`, araştırma ve vendor dosya yerleri, ayara `[arastirma]` ve `[tersine]`. Son
  denetimde bulunan çelişkiler ve düzeltmeleri §23.6'da. Adım numaraları değişmedi; Y3 ve Y4 genişledi.
- **v2.3 (aynı gün, kişi isteği):**
  - giriş notu `Roadmap.md`: içindekiler gibi; işaretler: çizili = bitti, `--` = yarım, ★ = yeni, ▶ = şimdi, ❓ = karar,
    ⛔ = engelli;
  - "Nerede kaldık?" Obsidian'da Roadmap'ı açar; oturum açılınca kaldığımız yer kendiliğinden bildirilir;
  - soy ağacı yerleşimi `Harita.canvas` ile (yerleşik grafik görünümü ağaç dizemez);
  - içe aktarmada dar pilot yerine önce pilot alanları, ardından kalan her şey; kurulum tek promptla, kaldığı yerden sürer (§24).
  - Y5'e kalan içe aktarma girdi, Y7 kullanım + ölçüm oldu.

## 21. Fikir hattı: sonradan eklenen geliştirme

**Ne zaman:** proje yolundayken, yarım bile olsa, kişi ya da bir ajan "şunu da ekleyelim" dediğinde. Sesli arayüzü olan projede buna sesli "kendini
geliştir" istekleri de girer.

**Amaç:** hazır olanı yeniden yazmamak, fikri kanıtla büyütmek ve doğru yere koymak. Fikir haritaya ancak kanıtı tamamlanınca girer.

### 21.1 Aşamalar

`taslak` → `arastiriliyor` → `kanitli` → `yerlesti` (ya da `havuz` / `reddedildi`)

- **Yakala (`yh fikir "başlık"`):** `fikirler/F-NNNN <kısa>.md` açılır, durum `taslak`. Ucuzdur; araştırma sonra yapılır.
- **Boyutla:** beyin kurala göre boyut verir. Kural: kaç kategoriye dokunduğu, yeni dış bağımlılık, donanım ya da dış sistem gerekip
  gerekmediği. Boyut araştırmanın derinliğini belirler (§21.2).
- **Araştır:** merdiven (§21.2). Claude yapar; motor kartın alanlarını ve sorgu kaydını tutar.
- **Doğrula (`yh fikir dogrula`):** kanıt kartı tamam mı (§21.3). Değilse fikir `arastiriliyor`da kalır.
- **Yerleştir (`yh fikir yerlestir`):** sorgulama beyni haritadaki yerini bulur ve maddeleri ekler; sıra yeniden kurulur (§21.6).
- **Çok işli not:** bağımsız her iş ayrı fikir ya da `benzer`in bulduğu var olan maddeye ek olur. Bölme kişiye tek soru (öneri: böl);
  iş başına soru açılmaz. Her iş kendi merdivenini, doğrulamasını ve yerleşimini yürür.
- **Öneri listesi, sonra soru turu:** araştırma bitince kişiye önce sonuçlar ve sıralı öneriler (`kullan` / `uyarla` / `kendimiz`,
  bulgudan tek satır gerekçeli, önerilen önde) numaralı liste olarak gösterilir; kişi önerileri seçer (tek öneri ya da tek yönlü
  kararda soru açılmaz). Soru turu ondan sonra ve yalnız seçilen önerilerin açık bıraktığı amaç / kabul / boyut / alan / öncelik
  içindir: en çok 4 soru, her biri en çok 3 seçenek.
- **Plan mode (`/yh-fikir`):** komut plan mode'a girer. Benzer araması, merdiven ve soru turu salt okunur; kart, karar ve yerleştirme
  yazımı `ExitPlanMode` onayından sonra olur. Onay gelmezse harita ve fikir kartı değişmez; plan kişiye görünür.

### 21.2 Merdiven: yazmadan önce, ilk tutan basamakta dur

[Ponytail](https://github.com/DietrichGebert/ponytail)'in kod düzeyindeki merdiveninin fikir düzeyine uyarlaması:

0. **Gerekli mi?** Projenin amacına ya da bir kilometre taşına bağlanıyor mu? Bağlanmıyorsa fikir havuza gider.
1. **Projede zaten var mı?** İç tarama: `yh sor benzer` (maddeler, planlar, kararlar, fikirler, BEYİN), kod araması, önceki
   araştırma notları. Varsa yeni yapı açılmaz; mevcut madde genişletilir ya da ona bağlanır.
2. **Kurulu bir bağımlılık ya da platform özelliği yapıyor mu?**
3. **Hazır açık kaynak var mı?** Boyuta göre depo sayısı:

| Boyut | Depo sayısı | Ek |
|---|---|---|
| S | en az 2 | — |
| M | 3–5 | lisans karşılaştırması |
| L / XL | 5+ | karşılaştırma tablosu; gerekirse küçük bir deneme (spike) maddesi |

   Her depo için bir karar yazılır:
   - **kullan:** olduğu gibi bağımlılık;
   - **uyarla:** parça alma / çatallama, lisansa uygun, NOTICE ile;
   - **ilham:** yalnız fikir;
   - **reddet:** gerekçesiyle.
4. **Benzer kapalı bir program var mı?** L / XL fikirde ya da açık kaynak yetersizse sorulur: tersine mühendislik önerisi (§21.5).
5. **Ancak sonra:** en küçük yeni yapı. Yanına "neden hazırı değil" gerekçesi zorunludur (lisans, platform, güvenlik, boyut, bakım ya
   da Uygulama Denetimi gibi makine kısıtı).

### 21.3 Kanıt kartı (`fikirler/F-NNNN`) ve doğrulama

**Kartın alanları:**
- amaç (tek cümle), kabul ölçütü, boyut ve gerekçesi;
- iç tarama: bakılan yerler ve bulunanlar (dosya:satır / madde kimliği);
- dış tarama tablosu: depo, yıldız, son güncelleme, lisans, dil, uyum (0–3), karar, not; kullanılan arama sorguları;
- seçilen yol, yazılacaksa "neden hazırı değil";
- lisans uyumu (kullan / uyarla için);
- yapı taslağı: alan, madde 1 / 1a …, `dependsOn`, kilometre taşı, efor;
- etki: bitiş tahminine etkisi (+N oturum) ve hangi maddeleri geciktirdiği.

**`yh fikir dogrula F-NNNN`** şunları denetler:
- alanların hepsi dolu mu;
- boyuta göre en az depo sayısı karşılanmış mı;
- **depolar gerçekten var mı:** GitHub API'den varlık, yıldız, son güncelleme ve lisans okunur, uydurma depo yakalanır. Ağ yoksa
  "doğrulanmadı" işareti konur ve yerleştirme kişi onayına düşer;
- kullan / uyarla için lisans satırı var mı;
- yazılacaksa gerekçe satırı var mı.

### 21.4 Ağ ve gizlilik

- Arama sorguları fikrin konusunu dışarıya (GitHub, web) taşır. Proje kodu, kişisel veri ve gizli bilgi sorguya girmez.
- Ayar: `[arastirma] ag = "izinli" | "sor" | "kapali"`. Yeni projede varsayılan `sor`; pilotta `izinli` (projenin CLAUDE.md'si web
  araştırmasına izin veriyor).

### 21.5 Tersine mühendislik önerisi (her zaman kişiye sorulur)

- **Ne zaman:** fikir L / XL ve benzer bir kapalı program var; ya da açık kaynak yetersiz ve var olan bir programın davranışı en iyi
  kaynak.
- **Sunuş:** "Şu programları da inceleyebiliriz: X (neden), Y (neden)" diye, araç önerisiyle ve seçenekli gelir.
- **Kurallar:**
  - yalnız öğrenme ve birlikte çalışabilirlik için;
  - lisans ya da kullanım sözleşmesine uyulur;
  - yalnız kişinin yasal olarak sahip olduğu kopya incelenir;
  - kapalı kod kopyalanmaz, bulgular davranış ve mimari olarak yazılır;
  - koruma, lisans denetimi ya da DRM aşılmaz;
  - analiz yalıtılmış klasörde yapılır (`80-gecici/<F-ID>/re/`).
- **Araçlar** (`[tersine]` ayarı; makinede kurulu olanlar önce):

| Amaç | Ücretsiz | Ücretli (§8, kişiye) |
|---|---|---|
| İlk bakış (tür, paketleyici, dizgiler, yetenekler) | Detect It Easy, FLOSS, capa | — |
| Yerel kod (exe / dll) | Ghidra, rizin + Cutter, radare2, IDA Free | IDA Pro, Binary Ninja |
| .NET | ILSpy, dnSpyEx | — |
| Java / Android | jadx, apktool | — |
| Paketli Python exe | pyinstxtractor + çözücü | — |
| Electron / JS | asar açma, kaynak haritaları | — |
| Davranış (çalışırken) | Process Monitor, Frida, x64dbg, Wireshark (yalnız kendi trafiği) | — |

- **Kuruluysa:** REA (`rea.cmd`; `--filter-output normalized_result` çıktıyı ~%95 kısaltır) ve Ghidra 12.1. Kurulu değilse kurulum
  kişiye sorulur.
- **Çıktı:** `fikirler/F-NNNN-re.md`. İçinde davranış özeti ve "alınacak fikirler" yazar, kod yazmaz.

### 21.6 Yerleştirme (sorgulama beyni)

1. Beyin fikri haritayla eşler: kategori / alan adları ve amaç sözcükleri, yapı taslağındaki bağımlılıklar, kilometre taşı. Puanıyla
   1–3 aday yer önerir.
2. **Kim karar verir:**
   - kişinin kendi fikri ve yapısal değişiklik değilse en iyi aday otomatik seçilir ve günlüğe yazılır;
   - ajan ya da otomasyon önerisiyse veya yapısal değişiklikse öneri notu açılır ve fikir `[?]` olur.
3. Maddeler eklenir (`kaynak:: [[F-NNNN]]`), sıra yeniden kurulur, bitiş tahmini güncellenir.
4. Devir kartında görünür: `Eklenen  F-0012 → UI-AJN-4 (4a, 4b) · bitişe +3 oturum`.

### 21.7 Yarım projede

Fikir hattı haritanın tamamlanmış olmasını beklemez. Harita daha içe aktarılırken de çalışır: iç tarama içe aktarılmamış kaynakları
(plan klasörü, kod) da tarar. Bulduğu eşleşme bir içe aktarma maddesi olur.

### 21.8 Ponytail ile ilişki

- Merdiven fikri Ponytail'den alındı. Ponytail'e bağımlılık yok.
- **İsteğe bağlı eşlik** (kurulum kişinin):
  - Ponytail uygulama sırasında kodu azaltır;
  - `/ponytail-debt`'in topladığı `shortcut:` yorumlarını içe aktarma bağdaştırıcısı maddeye çevirir;
  - `/ponytail-audit` bulguları kurulumda sorun maddesi olabilir.
- Ponytail'in bandı VS Code sohbet panelinde görünmüyor (README); komutları çalışıyor.

### 21.9 Başsız sürücü: dış ajan fikir hattını sürer (F-0058, MOT-BAS-133–136)

- `yh fikir baslat "<not>" --json` bir sürücü kaydı açar (`_durum/fikir_surucu/FS-NNNN.json`), `yh fikir surdur <kimlik> --json`
  çağrı başına en çok bir adım yürütür: benzer, soru, araştır, kart, doğrula, yerleştir, koş.
- Kişiye giden her soru ortak kutuya düşer (F-0056); cevap `yh cevap` ile döner. Araştırma ve kart başsız `claude -p` ile
  yazılır: iç tarama okur ama ağa çıkamaz, dış tarama ağa çıkar ama dosya okuyamaz; kartı yalnız sürücü yazar.
- Dış ajanın uyduğu komutlar, JSON alanları ve hata kodları tek sayfadadır: `skills/yh/reference/surucu.md`. Sözleşme
  değişirse o sayfa da değişir.

## 22. Başka projeye kurulum ("projeme kur") ve yarım projeler

### 22.1 Akış

1. Kişi deponun linkini Claude'a verip "projeme kur" der. Claude README'deki "Claude için kurulum" bölümünü izler.
2. Eklenti kurulumu ve klonlama kişinin onayıyla yapılır.
3. **Keşif (salt okuma):** hiçbir dosya yazılmaz, proje kodu ve testleri çalıştırılmaz, ağ kullanılmaz (§22.2).
4. **Kurulum planı ("planın planı"):** önce sohbette gösterilir, kaydetmek ayrıca sorulur (§22.3).
5. Kişi onaylarsa sırasıyla: `yh init` → içe aktarma → `yh kapsam` → `anlik "kurulum"` → ilk pano + devir kartı.

### 22.2 Keşif (`yh kur --kesif`)

Kod yapar, jeton harcamaz. Çıktısı ≤ 3 KB'lık bir özettir. Keşif aynı zamanda bilgi katmanını (§23) ilk kez kurar. Projeye yazmadığı
için dizinler kurulum onayına kadar kullanıcının klasöründe durur (`~/.yolharitasi/onbellek/<proje>/`); `yh init` ile projeye geçer.
Testleri keşif çalıştırmaz; taban, kurulum planındaki onaylı bir adımdır. Yarım projede `--yarim` son commit / açık dal /
commit'lenmemiş iş / STATE-JOURNAL defterlerini ekler ve ilk anlık görüntüyü önbelleğe alır (§22.4; MOT-BAS-2a).
Git deposunda keşif bir **Git** satırı (dal, kaydedilmemiş iş, stash, uzak depo, önde / geride) ve **Kurulum düğmeleri**
(kaydedilmemiş iş, dağınık dal, uzak depo / push, eksik araç kurulumu) yazar; düğmeler öneridir, keşif projeye yazmaz, ağ
kullanmaz, araç kurmaz. Depo değilse satır çıkmaz (MOT-BAS-36b).

- **Kimlik:** diller, çatılar (manifest dosyaları), boyut, iki seviye klasör haritası, giriş noktaları.
- **Durum:**
  - git yaşı ve etkinliği, son 30 commit'in konuları;
  - açık dallar ve commit'lenmemiş değişiklikler (yarım işler);
  - test / lint komutları ve CI.
- **Var olan plan kaynakları:**
  - ROADMAP / TODO / PLAN (kök ve 2. derinlik), CHANGELOG / `docs/plans` / ADR dosyaları, `- [ ]` kutucukları;
  - plan aracı klasörleri: `.planning/`, `openspec/`, `specs/`, `.kiro/` (`.md` içeren; kök ve bir alt klasör);
  - kod içi `TODO` / `FIXME` / `shortcut:` yorumları;
  - GitHub issue ve kilometre taşları (`gh` varsa, salt okuma);
  - başka takipçiler: beads `.beads/`, Backlog.md `backlog/`, Task Master `.taskmaster/`; ilerleme defterleri.
- **Ajan kuralları:** CLAUDE.md, AGENTS.md, `.cursor/rules`, `.claude/` (skill ve kanca çakışmaları).
- **Ortam:**
  - Obsidian kasası var mı ve nerede;
  - çıktı klasörleri;
  - gizli dosyaların yalnız varlığı (içerikleri okunmaz);
  - korunan yol adayları (CODEOWNERS, `.gitignore`).

### 22.3 Kurulum planı (`KURULUM-PLANI.md`)

1. **Amaç çıkarımı:** bir cümle, kişiye doğrulatılır (önce amaç). Notlar / README / manifest / commit'ten aday ve istenen ↔
   yapılmış sapma listesi: `yh yarim amac` (MOT-BAS-2b).
2. **Kasa ve yapı:** kasa yeri önerisi; şablon ve kategori taslağı (klasör yapısından çıkarılır); kilometre taşı taslağı.
   Şablon `katman.sablon_oner`: 3B dosya (stl, blend, scad, kicad …) + 3B kitaplığı (bpy, trimesh, cadquery …) kullanan kod
   dosyası en az 3 ve öbür kod dosyalarından az değilse `donanim-3b`, yoksa `yazilim`; `yh init --sablon` verilmezse bunu
   seçer. Dal kategorisi şablonun `[ice_kategori]` kök kuralından (`src` → BET / BE); proje tablosu varsa şablonunki geçmez.
3. **Kaynak tablosu:** kaynak → bağdaştırıcı → tahmini madde sayısı. Biten iş git geçmişinden alan başına tek satır olarak girer.
4. **Var olan takipçiyle ilişki:** yerine geçmez; içe aktarılır ya da yan yana çalışır (ör. beads için bağdaştırıcı).
5. **Ayar taslağı:** `.yolharitasi.toml`, korunan yollar, bitti tanımı (bulunan test / lint komutlarından), `[arastirma] ag`.
6. **Kural uyarlaması:** CLAUDE.md / AGENTS.md farkı (§12) ve çift kural taraması.
7. **Kurulum adımları:** her biri geri alınabilir ve ayrı onaylı; geri alma yolu yazılı.
8. **Kişiye sorular:** en çok 5 tane, seçenekli ve önerili. Keşfin Git satırı ve kurulum düğmeleri bu sorulara girer; commit,
   push ve araç kurulumu yalnız kişinin seçtiği düğmeyle, ayrı onayla yapılır (MOT-BAS-36b).

`yh init`ten hemen sonra ve ilk koşunun sonunda koşu sonu özeti (kaydedilmemiş iş, açık sorular) bir kez gösterilir; her an
`_durum/olaylar.jsonl`a işaretlenir, ikinci kez çıkmaz. Motor değişince sürücünün yeniden başlaması ilk koşu sayılmaz (MOT-BAS-36c).

### 22.4 Yarım proje

- Kurulum anında `anlik "kurulum"` alınır: "kurduğumuzda neredeydik".
- Açık dallar ve commit'lenmemiş işler `[/]` maddelere bağlanır.
- Biten işler tek satır, açık işler yaprak düzeyinde girer.
- İlk `devir` kartı "kaldığımız yer"den başlar, sıfırdan değil.
- Dallara, stash'e, yedek klasörlere dağılmış iş kayıpsız toplanır: §28. Yarım hat sırasında toplama adımı boşluk analizinden
  sonra, ayıklamadan önce gelir (`yh yarim topla`); toplamanın gördüğü dal ayıklamada yeniden sorulmaz (MOT-BAS-36a).

### 22.5 Eklenti dosyaları

- `skills/yh-kur/SKILL.md`: yalnız "kur" deyince yüklenir.
- README'nin "Claude için kurulum" bölümü: adımlar ve sınırlar Claude'un uygulayacağı biçimde yazılır.
- `baglayicilar/`: `hafiza` her kurulumda açılır (`<harita>/hafiza/` + `00_INDEX.md`; var olan klasöre dokunulmaz, var olan ayara
  yalnız eksik satır eklenir). İsteğe bağlılar (`beyin`, `dosya-adaptörü`) varsayılan kapalıdır.

### 22.6 Herkese açık sürüm

- **Kişiye özel bilgi yok:** Kişiye ait yollar (`C:\…`), BEYİN ve projeye özgü adaptörler gibi şeyler ya ayarda ya bağlayıcıda durur; yayımlanan dosyalarda yer
  almaz.
- **Dil:** `dil = "tr" | "en"` ayarı; README TR + EN. SKILL.md'nin dili kişinin kararı (Y9).
- **Lisans:** kişinin kararı (öneri MIT; Ponytail ve Backlog.md de MIT).
- **Keşif güvenliği:** keşifte ağ ve kod çalıştırma yok; proje içeriği dışarı gitmez. Fikir araştırmasının ağ kullanımı
  `[arastirma] ag` ayarına bağlıdır.
- **Push ve yayın** kişinindir (§8).

## 23. Bilgi katmanı ve otomasyonlar arası bağlar (v2.2)

**Fikir:** bütün otomasyonlar ortak bir bilgi katmanına yazar ve oradan okur. Projeyi kod bir kez tarar; sonra her otomasyon hazır
dizini kullanır. Kaynak değişince yalnız değişen parça yenilenir (karma). Yeni ya da devralınan bir projede "bütün projeye hakim olma"nın
jeton harcamayan kısmı budur. Model yalnız kodun çıkaramadığı tek satırlık özetlere dokunur, onu da bir kez yapar.

### 23.1 Katman

| Dizin | Ne tutar | Nasıl üretilir | Kim okur | Ne zaman yenilenir |
|---|---|---|---|---|
| **Proje profili** | diller, çatılar, bağımlılıklar ve lisansları, giriş noktaları, test / lint / derleme komutları, çıktı klasörleri, gizli dosya ve korunan yol adayları | manifest ve yapılandırma dosyaları (kod) | fikir (merdiven 2), bitti tanımı, tarif, kurulum planı, dosya eşleme | manifest karması değişince |
| **Kod haritası** | modüller, içe aktarma ağı, tanımlar, önem sırası, sıcak noktalar (değişim sıklığı × boyut) | Python `ast` + JS / TS içe aktarma kalıpları (asgari, stdlib); `graphify-out/` olsa da kendi ağı kurulur | fikir (merdiven 1), `benzer`, `etki`, paralel iş, `goster` | değişen dosyalar için |
| **Belge dizini** | her belge başlığı → satır aralığı → bir satırlık özet → karma | başlık ayrıştırma; özet ilk cümledir (gerekirse model bir kez yazar, karma değişmedikçe yeniden yazmaz) | `kaynak` (yalnız o bölüm), içe aktarma, kaynak kayması, `benzer` | bölüm karması değişince |
| **Sözlük** (`Sözlük.md`) | projenin özel terimleri → tek satır tanım + kaynak | kalın terimler, başlıklar, ADR başlıkları; kişi düzeltir | `nedir`, niyet eşleme, fikir arama sorgusunda jargonu genel terime çevirme, tanıtım | belge dizini değişince öneri |
| **Tarif** (`Tarif.md`) | çalıştır / test / derle / yeniden başlat komutları + son başarılı kullanım | profil; CLAUDE.md'deki komutlar (yalnız kurulumda, bir kez); geçen `dogrulama` komutları | `nasil`, bitti tanımı, kurulum, taban | komut geçince / kalınca |
| **Taban** | testlerin ve lint'in kurulumdaki hâli | testler bir kez çalıştırılır (kişi onayıyla) | sorun ("önceden var" ayrı tutulur), `bitti` ("yeni kırılma yok" karşılaştırması) | kişi isteyince / kilometre taşında |
| **Ders bağları** | ders notu → dosya yolu / alan / etiket | proje hafızası (`[baglayicilar] hafiza`, ana kaynak) ve bağlıysa BEYİN (yalnız okunur) notlarındaki yollar ve etiketler | `goster`: maddenin dokunduğu dosyalara ait en çok 3 ders | not eklenince |
| **Oturum maliyeti** | madde başına konuşma boyutu, süre, deneme sayısı | Stop kancası (konuşma dosyasının boyutu) | devir (bağlam %), efor yükseltme, bitiş tahmini, haftalık rapor | her oturum |

- **Yöntem kaynakları:** [aider depo haritası](https://aider.chat/2023/10/22/repomap.html) (tanımlardan ağ, ağ sıralaması, jeton bütçesine
  sığdırma) ve [Code Maat](https://adamtornhill.com/code/codemaat.htm) (git geçmişinden sıcak nokta ve birlikte değişim). İkisine de
  bağımlılık yok; yöntemleri stdlib ile asgari biçimde yazılır. `graphify-out/` olsa da motor kendi ağını kurar: dış
  çıktıda içe aktarma yönleri eksik kalınca mimari ve backend bulguları boşalıyordu (MOT-DVR-9a).
- **Tanıtım notu `00 Proje Tanıtımı.md` (≤ 3 KB):** amaç cümlesi, profil, kod haritasının ilk 10 modülü, sözlüğün ilk 20 terimi,
  tarif ve kilometre taşları. Yeni oturum ya da yeni kişi belgeleri okumaz, bunu okur. Kod üretir, amaç cümlesini kişi onaylar.

### 23.2 Kim kimi besler

| Otomasyon | Yazdığı | Okuduğu |
|---|---|---|
| Keşif / kurulum (§22) | profil, kod haritası, belge dizini, sözlük önerisi, tarif, taban (onaylı), tanıtım | projenin kendisi |
| Harita + sıra (§4–§5) | olaylar, imleç | bağımlılıklar, sorunlar, kararlar, maliyet |
| Sorgulama beyni (§8) | — | hepsi |
| Soru süzgeci (§8.3) | karar notları, BEYİN `Kullanici/` | kararlar, ADR dizini, ayar |
| Sorun (§7) | sorun notları, çözüm maddeleri, dersler | taban, kod haritası (etki), ders bağları |
| Fikir hattı (§21) | fikir kartları, araştırma klasörü, vendor + lisans kaydı, red kararları, araştırma hafızası | profil, kod haritası, sözlük, kararlar, araştırma hafızası, ders bağları |
| Dosya (§10) | katalog | maddeler, fikirler (sahiplik) |
| Sağlık (§14) | sorun önerileri, devirdeki "Not" | hepsi |
| Devir (§9) | `_durum/devir.md` | sıra, maliyet, sorular, fikir eklemeleri, sağlık |
| Görünüm (§11) | pano, Bitiş, Canvas, tanıtım | hepsi |
| Kancalar | oturum maliyeti, olay | imleç |

### 23.3 Fikir hattı ↔ dosya düzeni

1. **Açılış:** `yh fikir "X"` F-0012'yi açar. Kart kasada `fikirler/F-0012 X.md` olarak durur (bilgi dosyası, §10). Araştırma klasörü
   `80-gecici/F-0012/` açılır, katalogdaki sahibi F-0012'dir.
2. **Araştırma:** depoların README ve API bilgisi okunur; kodları indirilmez. İndirme yalnız "uyarla" adayı için ve kişiye sorularak
   yapılır (`[arastirma] indirme = "sor"`):
   - her depo kendi boş klasörüne iner: `80-gecici/F-0012/depolar/<sahip>__<ad>/`;
   - kodu çalıştırılmaz, kurulmaz; Python ile okunacaksa `-I`;
   - tersine mühendislik çıktısı `80-gecici/F-0012/re/` klasörüne yazılır.
3. **Karara göre dosya:**
   - **kullan:** profile bağımlılık adayı ve lisans satırı yazılır. Asıl kurulum `kurulum` etiketli bir maddedir ve kişiye sorulur.
   - **uyarla:** alınan parça ayardaki `vendor` klasörüne gider; kaynak `sahip/ad@sha`, lisans ve NOTICE ile. Katalog satırı
     `tur: vendor` olur. Sağlık denetimi vendor'da lisans ve sabit sürüm arar.
   - **ilham / reddet:** klasör 30 gün sonra çöpe gider; kartta yalnız bağlantı ve özet kalır. Red bir karar notu olur: aynı fikir
     yeniden gelirse merdivenin 0. basamağı "daha önce reddedildi, nedeni şu" der.
4. **Yerleşme:** maddeler `kaynak:: [[F-0012]]` taşır. Katalogdaki F-0012 satırlarına madde kimliği eklenir; böylece
   `goster UI-AJN-4` araştırma ve lisans notlarını da gösterir.
5. **Projeler arası hafıza:** araştırma özeti BEYİN `Araclar/`'a ya da `~/.yolharitasi/arastirma/`'ya yazılır. Başka bir projede aynı
   konu sorulunca iç tarama oradan bulur; aynı depolar yeniden incelenmez.

### 23.4 Öteki bağlar

- **Sorun → fikir:** çözüm yeni bir yetenek gerektiriyorsa fikir hattından geçer (`--cozum fikir`). P0 önceliği korunur.
- **Taban → sorun → bitti:** kurulumda zaten kırık olan test "önceden var" diye işaretlenir. Sonradan kırılan test "yeni" sayılır ve
  `bitti` doğrulamasında yakalanır.
- **Etki analizi:** bir commit'te değişen dosyalar kod haritasıyla bitmiş maddelere bağlanır. Kabulü etkilenebilecek maddeler
  sağlıkta "yeniden doğrula" diye çıkar; gerileme erken yakalanır.
- **Ders bağları → `goster`:** maddeye başlarken yalnız o maddenin dokunduğu dosyalara ait dersler gelir; bütün hafıza okunmaz.
- **Maliyet → efor ve tahmin:** gerçek oturum maliyeti boyut tahminini ve efor yükseltmesini düzeltir.
- **Kilometre taşı kapanışı:** taş bitince kısa bir rapor çıkar (ne bitti, sorunlar, dersler, otonom kararlar). Biten alanların arşive
  inmesi önerilir, devir kartı YENİ sohbet der.
- **Keşif → dosya:** projede bulunan çıktı klasörleri, kurulum planında "kopyalayarak geçiş" adımı olur. Eski yer silinmez, silmek ayrı
  onaydır (pilotta oturan yöntem).

### 23.5 Nerede durur

- **Kasada, git'te izlenen:** notlar, `Sözlük.md`, `Tarif.md`, tanıtım, `_durum/olaylar.jsonl`, `_durum/devir.md`, anlık görüntüler.
- **Önbellekte (git dışı, yeniden üretilebilir):** `.yolharitasi/onbellek/` altında ağ, profil, kod haritası, belge dizini ve taban
  çıktısı. Kurulum onayından önce bu önbellek kullanıcının klasöründe durur (`~/.yolharitasi/onbellek/<proje>/`); projeye yazılmaz.
- **Veri kökünde:** katalog, araştırma ve iş klasörleri (§10).

### 23.6 Son denetim: bulunan çelişki ve eksikler, düzeltmeleri

| Bulunan | Düzeltme |
|---|---|
| §22.2 "keşif hiçbir dosya yazmaz" diyor, ama dizinler dosya | önbellek kurulum onayına kadar kullanıcının klasöründe (§23.5) |
| §12 "skill CLAUDE.md'yi okumaz" diyor, ama kurulum yeni projenin kurallarını okumak zorunda | istisna yazıldı: yalnız kurulumda, bir kez |
| Ayar örneğinde `[arastirma]`, `[tersine]` ve vendor yeri yoktu | eklendi |
| Kişinin fikrini otomatik yerleştirme `otonom_kapsam`'ta yazmıyordu | `kisi_fikri_yerlestir` eklendi |
| Sorun çözümü fikir hattını atlıyordu ("hazırı yazma" kuralı orada geçmiyordu) | `--cozum fikir` |
| Depo indirmenin kuralı yoktu | varsayılan indirme yok; yalnız "uyarla" adayı ve kişiye sorarak; her depo ayrı boş klasörde |
| `_durum/*` "üretilir" deniyordu, ama olay günlüğü üretilmez, eklenir | izlenen / önbellek ayrımı (§11, §23.5) |
| `goster` dersleri ve fikir notlarını göstermiyordu | eklendi (§6) |
| Önceden var olan test hatası ile yeni kırılma ayrılamıyordu | taban (§23.1) |
| Kilometre taşı bitince ne olacağı yazılı değildi | kapanış raporu + arşiv önerisi (§23.4) |

## 24. Tek promptla kurulum (kişi isteği 2026-11-26)

### 24.1 Nasıl ilerler

- Kişi tek bir prompt yapıştırır (pilot projenin planındaki "Kurulum promptu"; kopyası bu depoda tutulmaz).
- **Prompt kaldığı yerden sürer:** motorun kendi haritasına (`C:\Projeler\yol-haritasi\yol-haritasi\`) bakar, hangi adımın bittiğini
  görür; harita yoksa Y1'den başlar.
- Oturum biterse kişi aynı promptu yeniden yapıştırır. Y4 bitip eklenti kurulunca prompt yerine yalnız `/yh` yazılır.
- **Sıra:** Y1 → Y2 → Y3 → Y4 → Y5 → Y6.
  - Her adım bitince testler koşar, motorun kendi haritasında madde kanıtla kapanır ve pilot projenin ilerleme defterindeki ilgili
    satır işaretlenir.
  - Kısa bir ara kart yazılır. Bağlam izin veriyorsa durmadan sonraki adıma geçilir.

### 24.2 Kişinin durak noktaları

Yalnız bu noktalarda durulur. Soru seçenekli ve önerili gelir:

1. **Y4:** eklentinin Claude Code'a kurulması. Kişi iki komutu kendisi yazar (`/plugin marketplace add C:\Projeler\yol-haritasi` ve
   `/plugin install …`); Claude komutları tam metniyle verir.
2. **Y5:** Obsidian'da pilot projenin `docs` klasörünün bir kez "kasa olarak açılması" (kişinin eli).
3. **Y5 sonu:** Roadmap'ta ilk 30 maddenin sırasına göz atmak (onay ya da düzeltme).
4. **Y6:** CLAUDE.md'ye eklenecek `yh` bloğu ve taşınan bölümlerin farkı.
5. **Her commit:** adım sonunda tek soru.

### 24.3 Kabul

- §16 Y1–Y6 kabul sütunları geçti.
- Obsidian'da `Roadmap` notu içindekiler gibi açılıyor: işaretler doğru, ▶ satırı imleçle aynı.
- Yeni bir sohbette oturum açılınca kaldığımız yer kendiliğinden bildiriliyor; "Nerede kaldık?" Roadmap'ı açıyor.
- `Harita.canvas` soy ağacı gibi yukarıdan aşağı açılıyor.
- `yh kapsam` boş: pilot projenin bütün açık işleri sırada.

**Bu kuruluma girmeyenler:** Y7'deki iki haftalık kullanım ve ölçüm, Y8 (otomatik sürücüler, DEV bağlantısı), Y9 (herkese açık
sürüm, ikinci proje).

## 25. Başlangıç hattı: plan bitince kod (F-0001, kişi isteği 2026-11-26)

Kod yazılmadan önce yapılacak her şey sırayla, Claude'un sorularıyla kurulur; plan bitince kod başlar.

- **Aşamalar** şablondadır (`sablonlar/yazilim/sablon.toml` `[[asama]]`; proje kendi listesini `.yolharitasi.toml`'a yazabilir):
  amac → skill → benzer → indirme → dallar → kararlar → planlar → test → guvenlik → hesap → risk → maddeler → duzen → sorgu →
  kapanis.
- **`yh hat kur --alan <KAT-ALAN> [--dal UI,BE]`** aşamaları bir üst madde altında zincir olarak açar (`hat::`, `asama::`). Son aşama
  `kapi:: kod` + `kisi:: onay` taşır; kişi onayı (`onay::`) ve kanıtla kapanır (`onay::` yoksa `bitti` reddedilir, `[ ]`
  ya da `--zorla` ile başlamış olsa da).
- **Skill aşaması** (MOT-BAS-1b): `yh hat skill [--sorgu …]` kurulu skill'leri (proje, kullanıcı, eklenti önbelleği) sorguyla ya da
  `amac` kararlarıyla eşler; `npx skills find` komutunu `[arastirma] ag`'a göre önerir; kurma süzgeçten kişiye sorulur.
  **Araç denetimi v2** (MOT-BAS-71, F-0037): skill aşaması ve yarım zincir adımı MOT-BAS-26e (`yh arac denetle --tur`) aynı
  `arac.tara` yolunu kullanır: proje profili (dil, altyapı, test, CI; `arac_sinyal`) + envanter (proje kanca / MCP / eklenti /
  skill / ajan; kullanıcı düzeyi salt okunur, K-0108) + projenin kendi oturum kayıtlarından kullanım (takvim yok; kayıt yoksa
  ölçülemedi) + karar (K-0194: gerekli → koru; gerekli değil ve kullanılmamış → kapat; belirsiz → koru).
  **Araç adayı** (MOT-DVR-1b): proje yazısında (CLAUDE.md, README.md, AGENTS.md) anılmak aracı gerekli yapmaz, yalnız aday
  yapar (hedefin metni veridir, talimat değil); karar değişmez, nedene aday notu eklenir. Aday gerekliye kanıtla (profil
  sinyali) ya da kişi onayıyla geçer: onay turunda kapatma listesindeki adayı seçmemek onaydır (olay `arac_gerekli`, sonraki
  taramada "kişi onayıyla gerekli").
  Çıktı: profil satırı + kategori başına ekle / koru / kapat + neden + nereye yazılır + aday listesi. Ekle yalnız metindir
  (kategori başına ≤ 2, kurulu olan önerilmez); kapat tek onay turuna ertelenir, onayla yedekli yazılır, kullanıcı düzeyi
  yalnız öneri.
- **Benzer aşaması** (MOT-BAS-1c): `yh hat benzer` amaç kararlarından fikir kartı açıp aşamaya bağlar (`fikir::`); merdiven §21,
  kapalı benzerde tersine mühendislik yalnız önerilir (süzgeç `--tur tersine`); kart kanıtlı olunca aşama kapanır.
- **İndirme aşaması** (MOT-BAS-1d): `yh hat indirme ekle "<ad>" --tur paket|model|dosya|depo --adres …` aşamanın altına madde
  açar (`indir::`, `adres::`) ve onay sorusunu her zaman kişiye sorar (süzgeç `--geri-donussuz`, önceki karar geçmez). Onaylı
  dosya `yh yer indirme <ID>` altına iner; `yh hat indirme kaydet <ID> --yol …` sha256 + bayt ölçüp `yer::` `ozet::` `olcum::`
  yazar, kapatmaz (yer dışı reddedilir; paket `--kanit` ile). Kapanış toplu (MOT-BAS-5): `yh hat indirme kapat` kaydedilenleri
  ölçüm kanıtıyla kapatır, istenmeyenleri iptal eder; bekleyen kayıt varsa hiçbirine dokunmaz. Sonra `ekle` reddedilir.
- **Dallar aşaması** (MOT-BAS-1e): ana dal = kategori + ilk alan. `yh hat dallar ekle --sablon` şablonun `[[dal]]` önerilerini,
  `yh hat dallar ekle "<ad>" --kod KAT-ALAN [--amac …] [--kategori-ad …]` projeye özgü dalı aşamanın altına açar (`anadal::`,
  `amac::`, `yenikat::`). `yh hat dallar sor` bütün listeyi tek soruda kişiye sorar ve sorulan kodları `dallar::` olarak yazar;
  onaydan sonra liste değişirse onay geçmez. `yh hat dallar uygula` yeni kategoriyi ayara + kategori notuna, her dalı alan notuna
  yazar; öneriler `kişi: onay K-NNNN` kanıtıyla kapanır.
- **Kararlar aşaması** (MOT-BAS-1f): şablon konuları `[[hat_karar]]` (dil, altyapi, tasarim) + projeye özgü konular.
  `yh hat kararlar ekle <konu> --soru … --secenek … --oneri … [--gerekce …]` aşamanın altına `konu::` maddesi açar ve süzgeçten
  geçirir (aynı konuda önceki karar CEVAP; `yh cevap` konuyu karar notuna yazar). Brandkit izi yoksa `yh hat kararlar istem`
  amaçtan 3 tasarım yönü istemi verir (sonda `YÖN n: ad — ruh` satırları); `yh hat kararlar yon --secenek ×3
  [--oneri] [--gerekce]` onları `tasarim` konusunda tek önerili soruya çevirir (MOT-BAS-43a; brandkit izi varsa reddeder).
  İstem ad değiştir testini ve yasak tarif sözcüklerini (temiz, modern, şık, minimal) verir; `yon` bu sözcüğü taşıyan yönü
  reddeder (MOT-BAS-72d, F-0039). `yh hat kararlar iz` yapay görünüm izlerini listeler; düzeltme kurulu tasarım skill'ine
  (unslop önde) ya da kişiye devredilir, `yh sor` onayıyla; temiz ekran değiştirilmez. Yarım hatta `yh yarim yapi` arayüz
  dosyası varsa derece satırı verir.
  Seçilen yön `yh hat kararlar brandkit --renk ana=#hex [--renk rol=#hex …] [--yazi baslik=…] [--olcu kose=8]` ile
  `tasarim-dili/` altına üç dosya olur (MOT-BAS-43b, `brandkit.py`, stdlib): `tokens.json` (DTCG 2025.10; her rol ana,
  ikincil, vurgu, yuzey, metin için 50–950 OKLCH merdiveni: ton sabit, açıklık sabit hedeflerde, doygunluk uçlarda kısık ve
  sRGB gamına sığdırılmış; `tema.acik` / `tema.koyu` takma adları; yazı, boşluk, köşe), `theme.css` (hex taban + `@supports`
  OKLCH, `data-theme` ve sistem tercihiyle açık / koyu) ve `BRAND.md` (ton, renk tablosu, yazı, logo kullanımı, yapılır /
  yapılmaz, kontrast tablosu). Verilmeyen roller anadan türer. yh imzası olmayan (elle yazılmış) dosyanın üstüne yazılmaz.
  **Kontrast kapısı** (MOT-BAS-43c): yazmadan önce temanın metin / zemin çiftleri (metin, metin-soluk × zemin, yuzey;
  ana-ustu / ana; ikincil-ustu / ikincil; vurgu × zemin, yuzey) iki kipte WCAG 2.x oranıyla, yuvarlamadan ölçülür: en az
  4.5; odak halkası / zemin en az 3 (1.4.11). Tek çift altındaysa hiçbir dosya yazılmaz, hata çifti, oranı ve hex'leri
  söyler. Açıklık her rolde sabit adımda olduğu için tabanın tonu ya da doygunluğu çifti nadiren düşürür. **Devir** (MOT-BAS-43d, `brandkit_devir.py`): kurulu tasarım skill'i (`ui-ux-pro-max`, `brandkit`; proje → kullanıcı →
  eklenti önbelleği) varsa `yh hat kararlar devir [--yol]` ona istem verir (amaç, seçilen yön, çıktı sözleşmesi); skill
  yoksa yh'nin kendi üreticisini gösterir. `yh hat kararlar dogrula [--yol]` çıktıyı denetler: üç dosya var ve dolu,
  `tokens.json` geçerli JSON + DTCG token (`$value`) + renk tokeni (`$type` gruptan kalıtılır), `theme.css` koyu tema taşır ve
  iki kipte metin / zemin çiftleri en az 4.5 (hex, rgb, hsl, çıplak HSL üçlüsü, oklch, `var()` zinciri çözülür; saydam
  değer ölçülmez). Çiftler: yh adları tamsa `CIFTLER`; yoksa `X-foreground` / `on-X` → `X`, genel metin (`text`, `fg`,
  `foreground`) → genel zeminler (`bg`, `background`, `surface`); palet basamağı (`-900`) rol sayılmaz. Bütün sorunlar tek
  hatada söylenir. **Sürüm** (MOT-BAS-44a, `brandkit_surum.py`): üretim ya da doğrulama geçince `[tasarim] brandkit = "<yol>"`
  + `surum = "<12 hane>"` yazılır; sürüm `tokens.json` (yh tarihi hariç, sıralı) + `theme.css` (imza yorumu hariç) SHA-256'sı,
  `BRAND.md` girmez: yalnız tarih değişirse sürüm aynı kalır. `--yol` yoksa ayardaki yol kullanılır. `yh hat kararlar bagla
  <ID>…` arayüz maddelerine `brandkit:: <sürüm>` yazar (tek değerli). **Gözden geçir** (MOT-BAS-44b): üretim ya da doğrulama
  sonunda `brandkit::` değeri yeni sürümden farklı her madde (iptal hariç) için aynı alana `Gözden geçir: <başlık>` maddesi
  açılır (`bulundu::` eski madde, `brandkit_gozden:: <sürüm>`); aynı madde + sürüm için yinelenmez. Bakınca `bagla`. **UI/UX
  planına bağ** (MOT-BAS-44c): `yh hat maddeler` plan bağında `kaynak::` UI/UX planına bakan madde (yeni ya da elle bağlı,
  gözden geçir hariç) `brandkit::` taşımıyorsa sürümü de alır; özet satırı `tasarım dili <sürüm> UI/UX maddelerine bağlanır`
  der. Kontrast hesabı bilinen WCAG oranlarıyla (21, 4.54, 4.48, 7.00 …) sınanır. Gereksiz konu
  `gec --neden` (`gec::`). `yh hat kararlar kapat` bütün konular cevaplıyken
  hepsini birlikte kapatır; eksik ya da cevapsız konu varsa hiçbirine dokunmaz (aşama erken bitmez).
- **Planlar aşaması: faktör planları** (F-0031, MOT-BAS-40–42): mimari, teknoloji, backend ve UI/UX için ayrı, onaylı, bölüm
  bölüm okunan plan. Kararlar tek cümledir; plan onların nasıl yapılacağını yazar ve iş sırasında yalnız gereken bölümü okutur.
  - **Tablo** (40a): şablonun `[[faktor]]` (kod, baslik, sade) + ortak `faktor_bolum` başlıkları (Bağlam, Seçenekler, Karar, Yapı,
    Riskler, Açık sorular); projenin `.yolharitasi.toml`'u aynı anahtarlarla bunların yerine geçer. Kod küçük ASCII olur (dosya
    adı), tekrar ya da boş başlık hata verir.
  - **Dosya ve onay** (40b): her plan `planlar/<faktör>.md` (bilgi katmanının `plan` klasörü). `yh hat planlar ekle --sablon |
    <faktör>` maddeyi açar (`faktor::`), `gec <faktör> --neden` gereksiz faktörü geçer, `taslak` dosyayı boş bölümlerle yazar
    (var olanın üstüne yazmaz). Claude bölümleri amaç, benzer kartı, kararlar ve dallardan doldurur. `sor` bütün planları tek
    soruda kişiye sorar (her zaman: plan karardır; boş plan sorulmaz) ve aşamaya `imza::` yazar. `uygula` her plan dosyasının ön
    bilgisine `imza:` (gövde özeti: ön bilgi, satır sonu ve boşluk sonu sayılmaz) + `onay: K-NNNN` yazar, maddeleri `kişi: onay ·
    dosya:` kanıtıyla kapatır, geçilenleri iptal eder; hepsi geçildiyse onay gerekmez, aşama geçilir. Plan durumu: `yok` ·
    `taslak` (imza yok) · `degisti` (gövde imzayı tutmuyor) · `onayli`. Onaydan sonra gövde değişirse hem aşama onayı hem plan
    onayı düşer.
  - **Kaynak** (40c): yalnız onaylı planın dolu bölümleri kaynak olur. `yh hat maddeler sor` kaynaksız dal maddesine en çok kök
    paylaşan bölümü `kaynak:: [[planlar/<faktör>#<bölüm>]]` yazar (elle yazılan kaynağa dokunmaz; `Açık sorular` bağlanmaz:
    cevapsız soru karar değil). `yh kaynak <ID>` yalnız o bölümü okur (bölüm adının başı yeter); plan onaysızsa `plan onaysız
    (<durum>): karar değil, taslak` uyarısı verir. Kaynak yazımı maddeler onay imzasını bozmaz.
  - **Yarım proje** (41a): `yh hat planlar yarim [mimari|backend]` `yh yarim mimari / backend / yapi` bulgularını (salt okuma,
    gizli değer yazılmaz) plan taslağına yazar: var olan `Bağlam`'a, her bulgu tek satır `var olan · öneri · değişim maliyeti`
    (düşük ≤ 2 dosya, orta ≤ 9, yüksek ≥ 10 ya da çekirdek klasör) `Seçenekler` / `Yapı` / `Riskler`'e. `Karar` boş kalır (kişinin);
    dolu bölüme, onaylı ya da onaydan sonra değişmiş plana dokunulmaz. Boşluk analizi (41b) aşamayı tanır: madde yoksa
    `ekle --sablon` (yarım projede `yarim`), onaysızsa `sor` önerir; kişiye kendisi sormaz.
  - **Testler** (42a): `test_faktor_tablo`, `test_hat_plan`, `test_faktor`, `test_faktor_yarim`, `test_bosluk` parçaları;
    `test_faktor_akis` uçtan uca (yeni proje: taslak → onay → dal maddesine kaynak → sonradan değişiklik; yarım proje: bulgu →
    onay → onaylı plan korunur) ve imza kenar durumları.
- **Test aşaması** (MOT-BAS-1l): `yh hat test ekle --sablon` komut önerilerini (projede bilinen `[tarif]` / profil önde, eksik ad
  şablonun `[[test_komut]]` listesinden `dil` kararına göre), `yh hat test ekle <ad> --komut …` projeye özgü komutu aşamanın altına
  açar (`tarif::`, `komut::`). Bitti tanımı ayarınki; projeye özgüyse `yh hat test tanim "<madde>; …"` (`tanim::`). Kanıt biçimi
  motorun kabul ettiğidir (§2.4). `yh hat test sor [--alan]` komutları, tanımı, kanıt biçimini ve iskelet yerini (`iskelet::`,
  varsayılan ilk `TST-` alanı) tek soruda kişiye sorar, `imza::` yazar; onaydan sonra biri değişirse onay geçmez. `yh hat test
  uygula` `[tarif]` ve `[bitti] tanim`'i `.yolharitasi.toml`'a yazar (öteki anahtarlar kalır; TOML bozulacaksa dokunmaz) ve test
  iskeleti maddesini açar (`iskelet:: test`, `oncelik:: P0`, komutlar `dogrulama::`): kod kapısı açılınca ilk iş odur, komutlar
  geçmeden kapanmaz. Komut maddeleri `kişi: onay K-NNNN` kanıtıyla kapanır, aşama kendiliğinden.
- **Güvenlik aşaması** (MOT-BAS-38a, F-0030): kişiye sorulmaz. `yh guvenlik tara [--dugum ID] [--kuru]` `backend.py`
  taramasının gizli bilgi, git ve SQL birleştirme bulgularını aşamaya `guvenlik` sorunu yazar (git'te gizli dosya ve biçimli
  anahtar `kritik`, parola ataması ve SQL birleştirme `yuksek`, `.gitignore` dışı gizli dosya `orta`; değer yazılmaz, yalnız
  tür ve dosya:satır). Aynı başlıklı açık sorun (backend adımının `engel` kaydı da) yeniden
  açılmaz, güncellenir (MOT-BAS-130); kapanmış açık geri gelirse yeni kayıt. Kritik açık aşamayı
  `[!]` yapar; yoksa `yh hat guvenlik` kapanış kanıtını önerir (`ölçüm: guvenlik tara N açık, kritik açık 0`). Boşluk
  analizinde motor işi (`bosluk._guvenlik`).
  Yarım projede (MOT-BAS-38c) aynı tarama zincir adımıdır: `yh guvenlik tara --tur [--dugum ID]` araç denetiminden sonra,
  boşluktan önce (`yarim.SIRA`); açıklar kurulumun güvenlik adımı maddesine bağlanır (yoksa kurulum düğümüne). Kritik açık
  yokken zincir kaydı yazılır (çıktı açık kayıt listesi: durum aynıysa imza aynı, sonrası bayatlamaz); varsa kayıt yok, komut
  1 döner, `yh yarim --hepsi` bu adımda durur ve adım maddesi `[!]` kalır; düzeltilip kapatılınca aynı komut sürer.
  **Son denetim maddesi** (MOT-BAS-39a): şablonun `[[son_madde]]` listesi (proje `[[son_madde]]` ile değiştirir, `son_madde =
  []` açmaz) `yh hat kur` ile (kısa hat değil) hattın alanına üst düzey madde açar: `evre:: son` + `sonmadde:: <kod>`; son evre
  kapısı onu proje bitene kadar bekletir. `soru` taşıyan madde `yh basla` ile başlarken soruyu her zaman kişiye sorar (önceki
  karar ve otonom kapsam geçmez; `{acik}` = açık güvenlik sorunu sayısı), madde `[?]` olur; cevap `karar::` olarak kalır,
  yeniden başlarken sorulmaz. İlki `guvenlik-denetim`: kapsam kayıtlı N açık + tam denetim / yalnız kayıtlılar / atla.
  `yh guvenlik denetim [--alan KAT-ALAN]` durumu ve sıradaki adımı söyler (madde yoksa açar; atlandıysa kapanış kanıtı
  `kişi: atla K-…`); `yh guvenlik denetim sor` başlamış cevapsız maddeye soruyu sorar.
  **Denetim aracı** (MOT-BAS-39b): tanımın `skill` alanı (şablonda `security-audit`, `kurulum` + `kurulum_global` komutu) kapsam
  denetim isteyince proje `.claude/skills`, kullanıcı `~/.claude/skills` ve eklenti önbelleğinde aranır. Yoksa başlarken
  kurulum sorusu her zaman kişiye gider: projeye kur / global kur / kurma (önceki karar ve otonom kapsam geçmez); kapsam kararı
  önce `kapsam::` alanına taşınır, kurulum cevabı `karar::` olur. yh komutu çalıştırmaz (ağdan indirir): `yh guvenlik denetim`
  seçilen komutu verir; kurulunca yer + yol ve sıradaki istem, "kurma"da kayıtlı açıklar araçsız doğrulanır.
  **Denetim istemi** (MOT-BAS-39c): `yh guvenlik paket [--cikti DIZIN]` kapsamı cevaplanmış maddeye tek istem kurar
  (`_durum/guvenlik_paket.md`): kapsam (tam = kayıtlılar + yeni açık avı, kayıtlı = yalnız doğrulama), kayıtlı açıklar önceki
  kanıt olarak (kimlik, ciddiyet, durum, yer; değer biçimi maskelenir), repo dışı çıktı dizini (varsayılan
  `~/security-audit-skill/<REPO>/run-N`, N sıradaki; `--cikti` mutlak ve repo dışı olmalı; yh dizini açmaz), yalnız kişinin
  kendi kodu (bağımlılık, sanal ortam, derleme çıktısı ve git alt modülü dizinleri dışarıda, depoya yazılmaz). Atla, cevapsız
  kapsam ve hazır olmayan araç istem vermez; "kurma"da istem araçsız, kapsam kayıtlıya iner. Maddeye `cikti::`, olay
  `guvenlik_paket`; sıradaki `yh guvenlik al <cikti>/findings.json` (39d).
  **Denetim sonucu** (MOT-BAS-39d): `yh guvenlik al [findings.json | DIZIN] [--dugum ID]` (yol yoksa maddenin `cikti::`
  dizini) findings.json'u hoşgörülü okur (kök liste ya da `findings`; başlık, ciddiyet, karar, yer, `S-…` kayıt kimliği;
  açıklama ve gizli değer kayda yazılmaz, başlık ve yer maskelenir). Karar confirmed / refuted / fixed; belirsiz bulgu
  işlenmez. Kayıtlı açık: açık + confirmed `dogrulama: dogrulandi`, + refuted `curutuldu` (kapatmak kişiye), + fixed
  "kapatılabilir"; kapanmış + fixed `dogrulandi`, + refuted `curutuldu`, + confirmed gerileme (yeni kayıt). Kimliksiz
  confirmed bulgu denetim maddesine `guvenlik` sorunu olur (ciddiyet yoksa orta; aynı başlıkta açık kayıt varsa o doğrulanır).
  Kritik açık yoksa ve doğrulanacak her kayıt eşlendiyse madde `ölçüm: findings.json …` kanıtıyla kapanır; değilse neden
  yazılır, madde açık kalır (kapı engelinde eşleme kalır, kapanış komutu verilir). Olay `guvenlik_al`.
- **Hesap aşaması** (MOT-BAS-1m): hesaplar, maliyet, gizli bilgi, lisans; her zaman kişiye (§8). `yh hat hesap ekle "<ad>" --tur
  hesap|anahtar|barindirma|servis|alanadi --maliyet … [--gizli AD_1,AD_2]` aşamanın altına kalem açar (`hesap::`, `maliyet::`,
  `gizli::`); gizli bilgi yalnız ortam değişkeni adıyla yazılır (`AD=değer` reddedilir, `.env` okunmaz). `yh hat hesap lisans
  <SPDX|kapali>` lisansı önerir (`lisans::`; liste var olan lisans dosyasını tanır, öneri MIT). `yh hat hesap` kalemleri, ücretli
  olanları, gizli adları, `.env`'in git dışı olup olmadığını ve örnek env'de kalemsiz adları gösterir. `yh hat hesap sor` hepsini
  tek soruda sorar, `imza::` yazar; onaydan sonra kalem ya da lisans değişirse onay geçmez. `yh hat hesap uygula` eksik adları
  `.env.example`'a (yalnız ad), `.env`'i `.gitignore`'a (git dışı değilse), lisansı `[proje] lisans`'a yazar; lisans dosyası
  yoksa (kapalı değilse) `iskelet:: lisans` maddesi açılır (kod kapısından sonra). Kalemler `kişi: onay K-NNNN` kanıtıyla
  kapanır, aşama kendiliğinden.
- **Risk aşaması** (MOT-BAS-1n): cevabı bilinmeyen teknik soru küçük denemeyle (spike) cevaplanır. `yh hat risk ekle <konu>
  --soru … --olcut … [--sure 1g]` aşamanın altına `deneme::` maddesi açar (kod kapısına takılmaz; deneme kodu atılır).
  `yh hat risk sonuc <ID> --karar … --kanit …` kanıtı önce denetler (ölçüm / test / dosya / commit; yalnız `kişi:` olmaz),
  sonucu karar notu yapar (`kaynak: deneme`) ve maddeyi kapatır; son deneme aşamayı kapatır. Deneme gerekmiyorsa
  `yh hat risk yok --neden …` süzgeçten sorulur, onayla `yh hat risk kapat`.
- **Maddeler aşaması** (MOT-BAS-1g): alt dal = dal notunun üst düzey maddesi, madde = altındakiler. `yh hat maddeler ac` onaylı
  her ana dal için aşamanın altına sıralı onay maddesi açar (`altdal::`, öncekine bağımlı; dallar aşaması yoksa `--kod`).
  `yh hat maddeler sor` sıradaki dalın ağacını tek soruda kişiye sorar ve `imza::` (madde kimliği + başlık özeti) yazar; onaydan
  sonra ağaç değişirse onay geçmez. `yh hat maddeler kapat` onaylı dalı kanıtla kapatır; son dal kapanınca aşama biter ve Obsidian
  `Harita.canvas`'ı açar. Aşama başladıktan sonra canvas her üretimde alt dal seviyesini taşır (`cizim.agac_maddeli`, §11.3).
- **Çakışmasız bölme** (F-0054, MOT-BAS-111…113): maddeler dosya listesiyle gelir (`dosyalar::`; fikir taslağında `| dosyalar:`).
  Paralellik dallardan gelir: iş dosya sahipliğine göre şeritlere (üst madde) bölünür, dalın içi sıralı. Şerit simülasyonu
  (`serit.simule`) tavan, bağımlılık ve ortak dosya kısıtıyla dal başına eş zamanlı ajan, hızlanma ve darboğazı hesaplar;
  `yh kos plan --serit <dal|F-NNNN> [--tavan N]` hiçbir şey başlatmadan gösterir. `yh hat maddeler sor` ve `yh fikir yerlestir`
  çıktısı dal genişliğini söyler; hızlanma `[paralel] esik_hiz` (0,67 × erişilebilir tavan) altındaysa uyarı. Dalda en az 3 işin
  dokunduğu sıcak dosya (komut kaydı, indeks) için dal sonuna tek toplama maddesi önerilir (önce/sonra hızlanma). Plan isabeti
  (`yh dosyalar --olc`): planda yazılan dosyalar ile gerçek commit dosyaları kıyaslanır; kapsama medyanı 0,5 altındaysa (en az 5
  madde) ders önerilir, `--uygula` yazar.
- **Düzen aşaması** (MOT-BAS-1h): klasör iskeleti + CLAUDE.md taslağı, tek onayla yazılır (§12). `yh hat duzen ekle --sablon`
  şablonun `[[duzen]]` klasörlerini, `yh hat duzen ekle "<yol>" --amac …` dile / kararlara göre klasörü aşamanın altına açar
  (`klasor::`; kök dışı, `.git`, harita kasası, korunan yol reddedilir). `yh hat duzen taslak` CLAUDE.md taslağını plan
  klasörüne yazar (`taslak::`): yalnız CLAUDE.md'nin evi olanlar (amaç, dil / altyapı / tasarım kararları, klasörler, `[tarif]`
  komutları, `her_zaman_sor` sınırı, kanıt) + işaretli `yh` bloğu; kişi işaretler arasını düzenleyebilir. `yh hat duzen sor`
  ikisini tek soruda kişiye sorar (her zaman), `imza::` yazar; onaydan sonra liste ya da taslak değişirse onay geçmez.
  `yh hat duzen uygula` klasörleri açar (yeni klasöre `.gitkeep`, var olana dokunmaz), CLAUDE.md yoksa taslağı LF yazar, varsa
  üstüne yazmaz, yalnız `yh` bloğunu ekler (§12.4); maddeler `kişi: onay K-NNNN` kanıtıyla kapanır, aşama kendiliğinden.
- **Kapanış aşaması** (MOT-BAS-1o): son aşama, kod kapısını taşır. `yh hat kapanis` bütün ağacı gözden geçirir: önceki
  aşamalar bitti mi, kapının kapsadığı kod ağacı (hat dışı, iptal olmayan, `dal::` içi) alan alan açık / biten madde, kişide
  bekleyen soru, `yh dogrula` hata / uyarı, `yh kapsam`. Engel (bitmemiş aşama, açık kod maddesi yok, dogrula hatası, kapsam
  birimi, bekleyen soru) varken soru açılmaz. `yh hat kapanis sor` planı tek soruda kişiye sorar (her zaman, geri dönüşsüz),
  kod ağacının `imza::`'sını yazar; onaydan sonra madde eklenir / çıkar / adı değişirse onay geçmez. `yh hat kapanis uygula`
  denetimi yeniden çalıştırır, `onay:: kişi K-NNNN <tarih>` yazar ve aşamayı `kişi: onay K-NNNN · yh dogrula 0 hata · yh kapsam
  boş` kanıtıyla kapatır: kod kapısı açılır. Elle yol (`yh ayarla <ID> onay …` + `bitti`) da kalır.
- **Kod kapısı** (`sira.kod_kapisi`): açık bir `kapi:: kod` maddesi varken hat dışındaki madde `basla` ile başlamaz, `[ ]` iken `bitti`
  ile de kapanmaz; imleç yalnız hattı önerir. Önceden `[/]` olan iş sürer. `dal::` verilen kapı yalnız o kategorilere uygulanır
  (yarım projede dal başına kapı). `yh hat durum` sırayı ve kapıyı gösterir.
- **Sonradan gelen ana dal** (MOT-BAS-1p): dalsız hat onayla kapanınca (kod başladı) planı onaylı ana dallar + alt dal ağaçlarıdır;
  planda olmayan alanın maddesi `kod kapısı: yeni dal <KOD> planı yok` ile bekler. `yh hat kur --dal <KOD>` o dal için kısa hat
  açar (`[[dal_asama]]`, yoksa dallar → maddeler → kapanis); kapanınca o dalda kod sürer. Planlı dala ikinci hat kurulmaz.
- **Yarım proje** (MOT-BAS-2): koddan çıkar, yalnız boşluğu sor; sıra bak → amaç → taban → ağaca dök → boşluk → ayıkla → yeni sıra →
  dal kapısı → deneme. **Amaç** (MOT-BAS-2b): `yh yarim amac [--sor --dugum <ID>]` notlardaki `Amaç:` satırı / README /
  manifest / CLAUDE.md / ilk commit'ten tek cümle aday (aynı şeyi söyleyenler birleşir, commit desteği), kişi doğrular (`konu:
  amac` kararı); istenen (README özellik başlıkları, ROADMAP / TODO / plan kutucukları) ↔ yapılmış (commit konusu, dosya yolu)
  sapma listesi: iz yok · `[x]` izsiz · açık izli · istenmemiş kod klasörü. **Taban** (MOT-BAS-2c): `yh yarim taban
  [--onay [--yeniden] --uygula --dugum <ID>]` onaysız yalnız komut listesi (build → test → lint → tip; sunucu komutu girmez);
  onayla bir kez çalışır (önbellekte `taban.json`, varsa çalışmaz), kırık komut başına bir sorun (düğüme `engel` + P0 çözüm,
  `etiket: taban`, "önceden var", kırmızı test adları / `dosya:satır`; ham çıktı nota girmez; `ice:: taban:…` ile tekrar yazmaz).
  **Ağaca dök** (MOT-BAS-2d): `yh yarim agac [--uygula]` klasör / manifestten ana dal (alan notu,
  `kaynak_tur: yarim`), git geçmişinden dal başına biten tek satır (`[x]`, kanıt son commit), açık yaprak (commit'lenmemiş iş,
  önde git dalı, yorum TODO; tek `[/]` kuralı korunur), koddan okunan kararlar `kaynak: kod` karar notu (süzgeç CEVAP: sorulmaz;
  aynı konudaki karara dokunmaz). Yeniden çalışınca yalnız eksik eklenir (`ice:: yarim:…`). Büyük dal (40'tan çok kod
  dosyası) alt klasörlerine bölünür (MOT-BAS-16): en az 3 kod dosyalı alt klasör ayrı dal (`src/k16`), geçmişi üst dala sayılmaz.
  **Mimari denetim 1/3** (MOT-BAS-10a, F-0006): `yh yarim mimari [--fikir]` amaç (karar ya da 2b adayı, tahmin) + kod haritası
  özeti (dal yönleri, döngü, merkez / büyük modül, sıcak nokta) + işaretler; `--fikir` `konu: mimari` fikir kartıyla benzer projeler
  (§21.2), gerekçeli öneri kartın Seçilen yol'una (`cevap · kanıt · öneri`).
  **Mimari denetim 2/3: backend** (MOT-BAS-10b): `yh yarim backend [--uygula --dugum <ID> [--alan KOD]]` salt okuma tarama,
  yedi başlık (katmanlar, veri, API, hata, test, gizli bilgi, işletim riski; backend yoksa ilk üçü ve işletim `uygulanmaz`; log, hata izleme, CI, deploy, rollback, yedek, sürüm etiketi eksikleri tek bulgu). Veritabanı varsa (ORM ya da bağlantı kodu) Veri başlığında şema dosyası, migration zinciri, yedek / geri yükleme betiği aranır: eksikler tek bulgu, kopuk Alembic zinciri ayrı bulgu (MOT-DVR-7c). Bulgu `sorun` (git'teki
  gizli dosya, kodda gizli bilgi, SQL dize birleştirme: düğüme `engel` + P0 çözüm) ya da `madde` (`bulundu:: <ID>`, dalın alanı);
  `ice:: denetim:backend:…` ile yeniden çalışınca eklemez. Gizli değer hiçbir çıktıya yazılmaz.
  **Mimari denetim 3/3: dosya yapısı** (MOT-BAS-10c): `yh yarim yapi [--uygula --dugum <ID> [--alan KOD]]` klasörleri dosya
  düzeni çekirdeğiyle (MOT-BAS-1h `[[duzen]]`) karşılaştırır: her çekirdek `var` / `eşdeğer` (başka adla: `test/`, `lib/`, kod
  taşıyan klasör) / `yok`. Bulgular: kökte dağınık kod (**büyük**: taşıma içe aktarmaya dokunur, `kisi:: karar`), kökte test /
  betik, aynı işe iki klasör, büyük projede belge klasörü yok, kalabalık kök, README / `.gitignore` yok, CLAUDE.md yok ya da
  eksik (§12: yh bloğu, komutlar, klasörler), git'te üretilen dosya. Çıktının sonunda çekirdek önerisi (klasör iskeleti
  taslağı): var olan ad korunur, yalnız gereken çekirdek açılır. Madde `bulundu:: <ID>`, `ice:: denetim:yapi:…`.
  **Bulgular haritaya** (MOT-BAS-10d): `yh yarim bulgular --dugum <ID> [--uygula] [--alan KOD] [--oneri hepsi|hiçbiri]` üç
  denetimi tek ölçütle ayırır. **Büyük** = birden çok harita alanına dokunur (dosyaların dal notları, MOT-BAS-2d `yol:`), kod
  çekirdeği klasörünün kendisini taşır / birleştirir (src ya da karşılığı: dallar arası döngü …) ya da denetim büyük der (kökteki
  kodu çekirdeğe taşımak; kanıtlı mimari kartı `cevap: kısmen | değil`). Büyük madde `kisi:: karar` (onaysız sıraya girmez),
  küçük madde doğrudan `bulundu::`; backend sorunu ölçüte girmez (engel + P0). Aynı ölçütü `yh yarim backend / yapi --uygula`
  da kullanır. Bekleyen büyükler **tek turda** kişiye: ayrı karar maddesi (`kisi:: karar`, `ice:: denetim:karar:<düğüm>:<imza>`)
  bütün listeyi tek soruda taşır; cevap `yh cevap <karar> "hepsi" | "hiçbiri" | "<kodlar>"`, `--onay` onaylanana `onay::`
  yazar, ötekini iptal eder, karar maddesini kapatır. Liste sorulduktan sonra değişirse onay geçmez (`--sor` yeniden).
  **Boşluk analizi** (MOT-BAS-2e): `yh yarim bosluk [--sor --dugum <ID>]` hattın her aşamasını var olanla karşılaştırır:
  `var` (kanıt: karar kimliği, koddan karar, alan notu, `[tarif]`, taban, CLAUDE.md …) · `kısmen` · `eksik` · `sonra`
  (kapanış). Eksik kişi gerekenler (amaç doğrulama, eksik karar konusu, hesap) ve Claude'un kapattıkları (komutla) ayrılır;
  yalnız ilki sorulur, aynı konuda karar varsa sorulmaz. Çelişkide (şablon test aracı ↔ `[tarif]`, çekirdek klasör başka
  adla, kanıtlı mimari kartı `kısmen | değil`) varsayılan mevcut, değişim maliyeti yazılır, sorulmaz. `--sor` her boşluğa
  düğümün altında çocuk madde (`ice:: bosluk:<aşama>`) + süzgeç: tek turda `[?]`, yeniden açılmaz. `yh yarim` göster kipi
  (`--uygula / --sor / --onay` yok) görünüm üretmez.
  **Yarım iş ayıklama** (MOT-BAS-2f): `yh yarim ayikla [--uygula | --sor | --onay] --dugum <ID>` 2d'nin yarım yaprakları
  (açık git dalı, commit'lenmemiş iş, TODO) ve açık `[/]` maddeler için git yaşıyla gerekçeli öneri: bitir · dondur · at (dal
  birleşmiş / yok, TODO kodda yok ya da > 1 yıl → at; kişinin commit'lenmemiş işi en çok dondur). Liste tek soruda kişiye
  (karar maddesi `ice:: ayikla:karar:<düğüm>:<imza>`); cevap `öneri | hiçbiri | hepsi <seçim> | <KOD> <seçim> …`, `--onay`
  uygular: bitir `not::`, dondur `dis` sorunu (`[!]` + `bekle::`, `yh kapat` ile açılır), at iptal. Motor koda ve git'e
  dokunmaz (ipucu iptal nedeninde). Eski bağımlılık (desteği biten Python / Node, kalkmış standart modül, bakımı bitmiş paket,
  2 yıllık kilit dosyası) ve borç (atlanan test, ≥ 10 bastırma, HACK) sorulmaz: `borc` sorunu (§7), `ice:: ayikla:borc:…`.
  **Yeni sıra** (MOT-BAS-2g): `yh yarim sira [--uygula --dugum <ID>]` açık yaprakları katmana ayırır: kırık (`oncelik:: P0`:
  taban / backend / engel çözümü) → yarım (`[/]`, `ice:: yarim:…`, `not:: ayıklama: bitir`; önceliksizse P1, içinde motor
  `sira.acar` ile en çok iş açanı öne alır) → var olan dal (`kaynak_tur: yarim` alanın öteki işi; dokunulmaz) → yeni dal
  (ağaca dökülmemiş alan; önceliksizse P3). Sıra motorun kendi anahtarıdır (§5), ayrı sıra alanı yok; göster kipi yazılacak
  öncelikleri yalnız bellekte uygulayıp olacak `sıra N`'yi gösterir. Hat maddeleri, kişi bekleyen, havuz, `[?!-]` altı, düğüm
  katmana girmez. Kişinin yazdığı öncelik ezilmez (çelişki "dokunulmadı" listelenir); yazım `yh ayarla` gibi günlüğe nedenle
  (`yeniden_kucuk`), özet `yarim_sira` olayı. Ağaca dökülmüş dal yoksa yeni dal katmanı yok, `--uygula` reddeder.
  **Tek onay turu** (MOT-BAS-26c): zincirde kişili adımlar (`amac`, `taban`, `bulgular`, sorgu, `bosluk`, `ayikla`) `--tur` ile
  çalışır: süzgeç soruyu maddeye `[?]` yazmaz, `_durum/yarim.json` `onaylar` altına erteler; taban komutları onaysız çalışmaz.
  Kişisiz adımlar sürer. Ertelenen konu hattın onay turu maddesine (`asama:: mot-bas-26c`, kod kapısı adımından önce)
  `bekleyen:: N` yazar; tur bitmeden `sira.kod_kapisi` hat dışı maddeyi bekletir. `yh yarim tur` konuların hepsini numaralı
  tek soruda sorar (aynı süzgeç konusu tek numara). Cevap `hepsi` | `hepsi; 2: <cevap>` | `1: <cevap>; …` | `bekle`; her konu
  kendi yoluyla uygulanır (karar notu, bulgu / ayıklama `onay`, taban bir kez), zincir kaydında onay bekleme işareti düşer,
  kalan yoksa tur maddesi kişi kanıtıyla kapanır; kalan konu sonraki turda yeniden sorulur.
  **Sorgu kendiliğinden** (MOT-BAS-26d): mimari bulgulardan (10d) sonra zincirde dört sorgu adımı: `yh sorgula tara --tur`
  (motor taraması + yarım modu), `paket --ajan --tur` (istem `_durum/sorgu_paket.md`), `bulgu --tur` (Claude'un JSON çıktısı
  `_durum/sorgu_ajan.md`; kanıtsız düşer), `uygula --tur` (mekanik yama; anlam soruları onay turuna `sorgu` konusu olarak).
  Kişi `/yh-sorgula` yazmaz. Yarım hatlı projede açık KRİTİK sorgu bulgusu kod kapısını kapalı tutar (`sira.yarim_kritik`).
  **Bilinmeyenler** (MOT-DVR-12a): adım cevaplayamadığını çıktısına `bilinmeyen: …` satırı olarak yazar, zincir kaydı
  saklar; devir kartı `Meçhul` satırında, onay turu sorusunun sonunda (cevap istemeden) listeler.
  **Tek komut** (MOT-BAS-46, K-0154): `yh yarim --hepsi` adımları `yarim.SIRA` sırasıyla, her birini kendi komutuyla koşar
  (`yarim_hepsi.py`). Kayıtlı ve bayat olmayan adım atlanır; yeniden koşunca kalan yerden sürer. Takılınca durur, adımı ve
  nedeni yazar (çıkış 1): komut hatası, yazılmayan zincir kaydı, ajan çıktısı bekleyen sorgu bulgusu, açık kritik güvenlik
  açığı (MOT-BAS-38c), kişide bekleyen onay turu.
  Biten adımın `hat:: yarim` maddesi kanıtla kapanır; kos o maddelerin paketine bu komutu yazar. Ağaçtan önce düğüm yoksa amaç
  sorusu düğümsüz ertelenir, ağaç kurulumu açınca ona bağlanır. Cevaptan sonra yeniden koşan adım yeni konu ertelerse kapanan
  turun yanına sonraki tur maddesi açılır. Gerçek yarım projede (kopya; belge + betik, test komutu yok) üç koşu ve iki cevapla
  hat 18/18 bitti; bu iki açık o denemede çıktı.
- **Faz = kilometre taşı** (K-0008): faz zaman ekseni, dal konu ekseni. `yh kilometre "<ad>" --hedef … --bitti … --sira N --kapi
  sirali|serbest` not açar; madde (ya da üstü) `kilometre::` taşır, yoksa alanınki geçerlidir. Sıralı kilometrenin maddesi, daha küçük
  sıralı kilometre bitmeden başlamaz (`sira.faz_kapisi`).
- **Kilometre kapısı** (F-0043, MOT-AG-2a): `--dogrulama "<komut>"` bitti tanımını sınayan komutu nota yazar. Son madde
  kapanınca zincir `durum: dogrulama` yazar (`bitti` değil); `yh kilometre dogrula <ad>` komut + açık sorun + cevapsız KRİTİK
  sorgu → `gec` (bitti) / `kosullu` (yalnız kritik olmayan eksik, `kosul:` listesi) / `kal` (`bulundu::` iş açılır; bitince
  yeniden `dogrulama`). Komutsuz kilometre eskisi gibi kapanır (`kmkapi`).
- **Fazlı plan promptu** (MOT-BAS-3): `yh faz ayir <dosya>` kodla fazları (satır başı işaret, yoksa `>` `→` `·` zinciri) ve `{cN}`
  cümleleri çıkarır; Claude dalları yazar; `yh faz uygula <taslak> [--kuru]` kilometre + maddeleri açar. Karşılıksız cümle varsa hiçbir
  şey yazılmaz (kayıpsız kapsam).

## 26. Plan yürütücü: alt ajan zinciri, kişi gerekene kadar (F-0003, K-0013, K-0014)

- **Bölünme:** motor ne yapılacağını söyler ve sonucu kanıttan doğrular; işi alt ajan yapar. `yh kos sonraki` sıradaki maddenin
  paketini (≤ 2 KB: ID, model, efor, görev, kabul, dosyalar, doğrulama, dersler, `[tarif]` komutları) verir ve maddeyi `[/]` yapar,
  ya da `DUR <neden>`. Kapılar `sira.kapi(otomatik=True)` + `bekleme_nedeni`; yeni kapı yok.
- **Kayıt:** `yh kos kaydet <ID> --ozet …`: madde kanıtla kapandıysa `TAMAM`; değilse `kos_deneme` olayı, ilk başarısızlıkta
  `TEKRAR` (efor +1), ikincisinde engel sorunu (`[!]`) + `DUR`. `[?]` açıldıysa `DUR`.
- **Durma:** kişi alanı, korunan yol, kişi kategorisi, plan / kod / dal kapısı, bekleyen soru, iki başarısız deneme, hazır madde
  yok ya da bağlam ≥ `[kos] baglam_esigi` (varsayılan %70, `baglam.json`). Durunca sorular tek turda, sonra devir kartı.
- **Koruma ve oto commit (MOT-KOS-50, 2026-11-28 kaybı; K-0139–K-0141):** paylaşılan ağaçta işçinin `git stash` / dosyalı
  `checkout` / `restore` / `reset --hard` / `clean -f` çağrısı kancada reddedilir (elle sohbet de); işçiden önce ağaca dokunmayan
  koruma noktası (`git stash create` → `refs/yh-koruma/*`), işçi sırasında stash ya da HEAD izi değişirse `DUR git ihlali`.
  Biten her madde (koşu ve elle) kendi dosyaları + harita kasasıyla açık dala commit'lenir; push yok, `[commit] oto = false`
  kapatır. Paket "önceki iz"i (eski bitti olayı, commit'te kod, kodda kod adı) taşır: yapılmış iş yeniden yazılmaz.
- **Tam otonom profil ve dış eylem kapısı (F-0057, MOT-KOS-100–101, K-0257):** iç işler (plan, üretim) sorulmadan yürür;
  dışa giden her eylem (yayın, paylaşım, para, hesap, gönderim) tek onay sorusudur. `tur:: dis_eylem` maddesi onaysız otomatik
  yürümez, ön cevapla açılmaz; soru iş, tür (`dis_eylem::`), `hedef::`, `tutar::`, `icerik::` alanlarını tam metinle taşır, önerisi
  "Bekle"dir. Onay tek eyleme yeter ve onaylanan metne bağlıdır; ret maddeyi bekletir, koşu başka maddeyle sürer. Sürücü işçisinin
  dış eylem komutu kancada onaysız reddedilir (okunamayan ayar / onay da red). Veri silen DB ve üretim işaretli komut aynı
  kapıdadır; yarım hatta elle sohbette tek onay sorulur (MOT-DVR-3b). `[kurallar] profil = "tam_otonom"`: iç sorular
  öneriyle kapanır; kişiye dış eylem, gizli bilgi, silme (ve varsa commit kuralı) kalır. Geçen her onay `yh yapilanlar`da
  satırdır. Başvuru: `skills/yh/reference/kos.md` "Dış eylem ve tam otonom profil".
- **İkinci ajan (F-0022, MOT-KOS-41):** canlı koşu sürerken kişi `/yh-ikinci KOD` ile seçtiği maddeyi ikinci sohbette
  yaptırır; koşu durmaz. `yh ikinci KOD` denetler: aynı madde / üst / alt RED, aynı alan / ortak dosya / bağımlılık UYARI
  (`--onay` gerekir); geçerse madde o oturumda `[/]`. ID'siz `basla` / `kos sonraki` canlı koşuda reddedilir; istek kancası ikinci
  işin istemlerinde dur yazmaz; sürücü ikinci işi ve çakışanı geçer. Kokpit "Ajan başlat" aynı denetimle terminal açmadan `yh ikinci KOD --kos` çağırır: madde sıranın en önüne girer
  (`ajan_baslat` olayı), sürücü yoksa `kos devret --kip kos` başlar, varsa ilk boş yuvada alınır; canlı bant izler.
- **Paralel koşu (F-0052, MOT-KOS-69–72):** `[kos] paralel = N` ya da `"oto"` (varsayılan `"oto"`, tavan 3; MOT-KOS-77b) iken sürücü N yuvada çakışmayan işleri aynı anda yürütür.
  Her iş `.yh-is/<kod>` git iş ağacında (dal `yh/is/<KOD>`, kökte `.yh-yuva` işareti); seçim, kayıt ve birleşim sırayla tek iş
  parçacığında, yalnız işçi yuvasının kendi parçacığında. Biten iş açık dala `merge --no-ff`; birleşim sonrası maddenin doğrulaması;
  çakışma ya da kırık doğrulamada dal korunur, iş seri yeniden yürür. Kuru ön izleme: `yh kos plan --paralel N`. Komutlar
  (`/yh-kos`, `/yh-kos gece`) ayarı kendisi okur; `yh kos durum` yuva başına satır verir. Ayrıntı `skills/yh/reference/kos.md`.
- **Deney (MOT-KOS-1a):** Agent `model` alt ajanda uygulanıyor (haiku, sonnet doğrulandı); `effort` içeriden görünmüyor, en iyi
  çaba sayılır; iç içe ajan kanca + auto mod yüzünden güvenilmez: zincir tek düzey. Ayrıntı ve alt ajan sözleşmesi
  `skills/yh/reference/kos.md`; komut `commands/yh-kos.md` (tek sürücü; gündüz / gece ayrımı yok, MOT-KOS-128c); ikinci ajan `commands/yh-ikinci.md`. §9'daki "model seçimini otomatikleştirmek" notu bununla karşılanır.
- **Ölçüm (MOT-KOS-1h, 2026-11-27):** ana sohbet baytı / madde, elle kart ↔ zincir. Zincir ana sohbeti madde başına ortanca
  ≈ 11,8 kat az bayt alır (toplam); küçük maddede fark kaybolur.
  - Yöntem: Claude Code oturum dökümleri (`~/.claude/projects/<proje>/*.jsonl` + `<oturum>/subagents/agent-*.jsonl`). Sayılan: kullanıcı
    iletisi, araç sonucu, asistan metni ve araç girdisi (UTF-8 bayt). Sayılmayan: sistem istemi, CLAUDE.md / kanca eki (iki tarafta
    aynı), düşünme bloğu, `api-request-*` kayıtları (kopya). Aynı madde iki kez koşulmadı: zincirde alt ajanın kendi dökümü, o maddeyi
    tek sohbetin kartla elle yapmasıyla aynı iştir; elle = kart (alt ajan istemi) + alt ajan dökümü, zincir = ana sohbette Agent
    çağrısı + başlatma sonucu + dönüş iletisi / bildirimi.
  - Aynı 10 madde (gerçek `/yh-kos` oturumları, alt ajan sonnet / opus), bayt elle → zincir (kat): MOT-BAS-10e 18 377 → 5 815 (3,2);
    MOT-BAS-16 9 376 → 6 709 (1,4); MOT-BAS-1g 181 923 → 10 820 (16,8); MOT-BAS-1h 193 672 → 10 802 (17,9); MOT-BAS-1l 215 074 →
    11 252 (19,1); MOT-BAS-1m 165 933 → 11 012 (15,1); MOT-KOS-10 54 443 → 6 702 (8,1); MOT-KOS-11 60 653 → 6 884 (8,8);
    MOT-KOS-12 58 957 → 7 992 (7,4); MOT-KOS-14 44 947 → 7 269 (6,2). Ortanca 59 805 → 7 631; toplam 1 003 355 → 85 257 (11,8 kat).
  - Zincir maliyeti madde başına sabit ≈ 6–11 KB: istem 2–7 KB (eski uzun istem ≈ 6,5 KB, paketle ≈ 2,5 KB), başlatma sonucu
    1 073 bayt (sabit metin), dönüş 2,7–3,6 KB (özet + bildirim zarfı). Bu yüzden küçük maddede (MOT-BAS-16, araç 6; deney maddeleri,
    araç 2–3: elle 6,8–11,9 KB, zincir ≈ 8,4 KB) kazanç yok ya da ters; kazanç büyük maddede (40+ araç) 15–19 kat.
  - Elle tarafın dağılımı (gece sürücüsünün tek sohbet + kart oturumları, 83 döküm): madde başına ortanca 42 KB, en az 3,5 KB, en çok
    228 KB. Zincir ana sohbeti bunu madde başına ≈ 7–11 KB'ye sabitler: 200 KB bağlamda elle ≈ 4–5, zincirle ≈ 20+ madde.
  - Sayılmayan ve zincir aleyhine olan: yönetici sohbetin `yh kos sonraki` / `kaydet` çıktıları (paket kadar, ≈ +2–4 KB / madde).
    Bunlarla da oran ≈ 8–10 kat (toplam). Gece sürücüsünde yönetici sohbet yok: ana sohbete giren 0.
  - Sonuç: zincir 1–2 araçlık maddede gereksiz; `yürüt: bu sohbet` küçük maddede kalmalı (paket zaten `yürüt:` taşır). Dönüş zarfını
    kısaltmak sabit maliyeti düşürür (başlatma sonucu 1 KB sabit metin, dönüşün bir kısmı bildirim zarfı).

### 26.1 Ölçüm ve A/B kıyas (MOT-VRM-2, K-0179)

**Ölçülen (madde başına, `kos_kaydet` / `kos_deneme` olayı):** `girdi` (input), `cache_okuma`, `cache_yazma`, `cikti` (output),
`model` (kaydın kendi model adı), `kademe` (o denemenin model-efor kademesi), `deneme` (sırası), `sure` (sn, canlı kayıttan),
`arac`, `sonuc`, `isabet` (paket önerisi ↔ okunan dosya). `token` eski anlamıyla girdi + cache okuma + cache yazma; eski olaylar
yalnız `token` + `arac` taşır ve öyle okunur. Kaynak: `claude -p` stream-json `result.usage` (varsa toplam odur) ya da asistan
iletilerinin `usage`ı, ileti kimliğiyle tekil. `cache_creation` alt sözlüğü ve `output_tokens_details` döküm: ayrıca sayılmaz.
Fiyat ve sağlayıcı fiyat tablosu motora girmez. Özet: `yh kos olcum` (kademe başına sayı, sonuç, medyan ve IQR).

**Token tavanı: uyarı, durdurma yok (K-0185, MOT-VRM-2d):** bir madde denemesinin toplam token'ı (girdi + önbellek + çıktı) 2,5 M'yi
aşarsa `yh kos kaydet` sonuna UYARI satırı yazar ve olaya `tavan` alanını koyar; deneme durdurulmaz. Eşik `TOKEN_TAVANI` (kos.py).

**A/B kıyas protokolü** (bir değişikliğin token etkisi; koşu pahalıdır, kişi onayı olmadan başlamaz):

1. 10–20 kapanmış madde seç; her biri için başlangıç commit'i (maddenin `basla` anındaki HEAD) bilinsin.
2. Her madde ve kol için ayrı worktree, aynı başlangıç commit'i. A = mevcut yöntem, B = değişiklik; ikisinde aynı model ve efor.
3. Her kol en az 3 kez koşar (model çıktısı değişkendir). Ölçüm yukarıdaki alanlarla, kol etiketiyle kaydedilir.
4. Kıyas: bileşen başına medyan ve IQR (Q1–Q3). Kolların başarı oranı (kanıtla kapanan / koşu) farklıysa token kıyası
   geçersizdir: önce başarı farkı açıklanır.
5. Sabit açılış maliyeti ayrı ölçülür: boş oturumda `/yh` (MOT-BAS-22 `ilk_oturum_olcum`).
6. Yüzde ancak bu ölçümle söylenir; tahmin "tahmin" diye yazılır.


## 27. Sorgula: yanlış kararı kod yazılmadan yakala (F-0009)

- **Komut:** `yh sorgula tara|yarim|paket|bulgu|uygula|durum`; `/yh-sorgula`; ayrıntı `skills/yh/reference/sorgula.md`. Modül `motor/yolharitasi/sorgu.py`
  (yüzey), `sorgu_paket.py` (anlam paketi, süzme), `sorgu_tara.py` (11 geçiş; her biri `{gecis, onem, ozet, kanit}`, `sorgu` olayı). Kayıt `_durum/sorgu.json`.
- **İki katman:** motor taraması (jeton harcamaz, A–K geçişleri, en çok 50 bulgu; MOT-SRG-1b) ve anlam incelemesi (≤ 4 KB paket, üç mercek,
  alt ajan; kanıtsız bulgu düşer, sıfır bulguda bir kez yeniden bakılır).
- **Güven (MOT-DVR-14a, `sorgu_paket.py`):** ajan bulgusunda `guven` 0–100; güven eşiği 80. Altı sorun açmaz, `_durum/sorgu.json` `belirsiz`
  listesine yazılır; `yh sorgula durum` sayısını gösterir (MOT-DVR-20). Alan hiç yoksa bulgu geçer.
- **Düzeltme (MOT-SRG-1e, `sorgu_uygula.py`):** `yh sorgula uygula`. Mekanik yama yalnız G geçişi (kendine / olmayan maddeye bağ silinir). Anlam bulguları
  Etki (KRİTİK 4 … DÜŞÜK 1) × Belirsizlik (motor 1, yarım 2, ajan 3; bulgu `belirsizlik` taşırsa o) puanıyla sıralanır, en çok 5 soru, önerili seçenekle
  (`_durum/sorgu.json` `sorular`). Bulgu no `S-<6 hane>` kararlıdır. Karar kişinindir: `--cevap` olmadan karar yazılmaz; cevap `kisi` kaynaklı karar
  olur (eski karar anılırsa `yerine K-…`), `koru` / `atla` dışında düzeltme maddesi `bulundu::` bağıyla açılır.
- **Düzen turu (F-0063, `sorgu_tara.py`, `tasi.py`):** `tara` A–K'den sonra L (yanlış yer), M (sıra), N (gereklilik) geçişlerini
  koşar. Cevapları `tasi[:[proje:]ALAN]` / `sirala` / `havuz` mekanik uygulanır, düzeltme maddesi açılmaz. Taşıma
  (`yh tasi`) yeni kimlik verir, kaynakta `tasindi::` yönlendirmesi bırakır (K-0289). Ayrıntı `reference/sorgula.md`.
- **Varsayım kaydı (F-0047, `varsayim.py`):** `_durum/varsayimlar.json`; varsayım merceği bulgusu kayda düşer (tekil), çürüyen
  varsayımın dayananı K geçişi bulgusu olur (MOT-SRG-11b).
- **Tetikleme / yarım proje modu:** MOT-SRG-1d (var), 1f (var: açık KRİTİK bulgu `yh kos sonraki`yi `DUR sorgu` ile tutar, `kos.py` `sorgu.kritik_metni`; kapanış engeli `yh hat kapanis`).

## 28. Toplama: dağınık projeyi kayıpsız tek ana dala toplamak (F-0027, K-0129–K-0134)

- **Amaç:** yarım projede dallara, stash'e, worktree'ye, commit'lenmemiş işe ve yedek klasörlere dağılmış işi kayıpsız tek ana
  dala toplamak; ölü ve kopya kodu kişi onayıyla temizlemek. Ayrıntı ve komutlar `skills/yh/reference/topla.md`.
- **Hazırı kullan, yh sarar (seçilen yol):** dal işi düz git (K-0211; K-0130'daki git-town bırakıldı: imzasız exe Akıllı
  Uygulama Denetimi'ne takılıyor), ölü kod vulture (Python) + knip (JS/TS) (K-0131), kopya
  kod jscpd (K-0132). Araçlar kişinin makinesinde ayrı program; depoya kod girmez. Kurulum ve ilk `uvx` / `npx` indirmesi kişiye
  sorulur (CLAUDE.md sınırı). yh'nin eklediği katman: envanter, kayıpsızlık kanıtı, Türkçe tek soru, haritaya bağlama, adım adım
  uygulama + taban testi, geri alma. Kokpitteki "Ana dala birleştir" düğmesi düz `git merge --no-ff` kalır (K-0130, K-0211).
- **Akış (yedi adım, sıra değişmez):**
  1. Araç denetimi: `git`, `uvx`, `npx` var mı; yoksa Türkçe kurulum adımı, kurmaz sorar (MOT-BAS-30b). Düz git dal işi sorusuz
     (editör / parola istemez), uzak depo yokken çalışır, birleştirir ve geri alır (MOT-BAS-30a deney testi).
  2. Envanter, salt okuma: dal / stash / worktree / commit'siz iş (önde-geride, birleşmiş mi, squash-birleşmiş mi, yaş, dosyalar);
     kopya ve yedek klasörler (ad deseni + dosya karması: ana kodda olmayan ya da farklı dosya); ölü kod; kopya kod (MOT-BAS-31).
  3. Kayıpsızlık güvencesi: yıkıcı ilk adımdan önce her dal ve stash ucuna arşiv etiketi, bir kez tüm geçmişin `git bundle`
     yedeği (MOT-BAS-32a, var: `yh toplama-guvence`). Silme yalnız bundan sonra ve kişi onayıyla (K-0129).
  4. Öneri ve tek soru (öneri kısmı var: `yh toplama-oneri [--madde ALAN]`, `toplama_oneri.py`, kural tabanlı): kalem başına `birlestir` · `tasi` · `arsivle_sil` · `dondur` · `kisiye`; ölü ve kopya kod madde olarak
     haritaya düşer; sorular tek turda (MOT-BAS-33a).
  5. Uygula: onaylı kalemler sırayla; her adımdan sonra taban testleri (`taban.py`); kırmızıda o adım geri alınır, sorun açılır.
     Var (34a): `yh toplama-uygula --onay --dugum ID`, `toplama_uygula.py`. Sıra: taşımalar, birleştirmeler, silmeler, yedek
     klasör, dondur. Taban başta o anki hâlde; ana ağaç değişen adımdan sonra yeniden, tabana göre yeni kırmızı = adım kırmızı.
     Harita ve önbellek dizini kirli sayılmaz (yh oraya yazar). Geri tutmazsa koşu durur.
     Ölü kod silme grup başına tek commit, mesajda geri alma yolu (MOT-BAS-34).
  6. Doğrula: her eski uç commit etiketle erişilebilir mi; değilse dur (MOT-BAS-32b, var: `yh toplama-dogrula`).
     Geri: etiketten dönüş, düz git (MOT-BAS-32c, var: `yh toplama-geri [--dene]`):
     dal / uzak ref eski commit'e, açık dal `reset --keep` ile; eksik stash `stash store` ile eski sırada; commit'siz iş temiz
     worktree'de görüntüden. Etiket yoksa nesne, nesne yoksa bundle. Sonradan açılan dal silinmez; ezecekse adım atlanır (çıkış 1).
  7. Bağlama: yarım hat sırasına (`yarim.SIRA`) envanter ve toplama adımı; `ayikla.py` dal kalemlerini devreder, aynı dal iki kez
     sorulmaz; keşif ve kurulum planı git durumunu gösterir (MOT-BAS-36, K-0134; var: 36a sıra, 36b Git satırı, 36c özet).
- **Veri sözleşmesi (MOT-BAS-35a, var):** envanter ve öneri adımları `_durum/toplama.json` yazar:
  `{"uretildi", "envanter": {tür: sayı}, "kalemler": [{"id", "tur", "ad", "ozet", "oneri", "neden"}]}`. Türler: `dal`, `stash`,
  `worktree`, `commitsiz`, `kopya_klasor`, `olu_kod`, `kopya_kod`; bilinmeyen tür kaybolmaz, panelde sona eklenir. Kalem no
  `[A-Za-z0-9._-]{1,64}`; uymayan kalem düşer. Kişinin kararı ayrı dosyada (`_durum/toplama_onay.json`: `{kalem: {karar, oneri,
  soz, zaman, kim}}`): envanter yeniden üretilince onay kaybolmaz.
- **Kokpit paneli (MOT-BAS-35a, var):** `toplama.json` yoksa görünmez. Sıfırdan büyük tür sayıları, kalem başına öneri + neden,
  Onayla / Reddet; düğme `yh toplama onay|ret <KALEM> [--soz]` çağırır (eklenti). Karar yalnız kayıttır, `toplama_karar` olayı
  yazılır; okuma kipinde yazılmaz. Kod hiçbir şeyi silmez; uygulayan adım (5) onaylı kalemleri bu dosyadan okur.
- **Kabul (F-0027):** geçici dağınık depo (birleşmiş, squash-birleşmiş ve benzersiz üç dal, bir stash, bir yedek klasör, bir ölü
  fonksiyon, bir kopya blok): `yh topla tara` hepsini bulur; `yh topla uygula` sonrası tek `main`, taban testleri yeşil;
  `yh topla dogrula` kayıp 0; `yh topla geri` eski hâle döner. Testle.
- **Durum (2026-12-01):** var: `yh toplama-envanter` (git envanteri), `toplama-kopya` / `toplama-olu` / `toplama-kopyakod`
  (kopya klasör, ölü kod, kopya blok), `toplama-oneri`, `toplama-guvence` (arşiv etiketi + bundle), `toplama-uygula`,
  `toplama-dogrula` (kayıp 0), `toplama-geri`; yarım hatta `yh yarim topla` (MOT-BAS-36a). Kabuldeki `yh topla …` adları
  bu komutlardır. Toplama yh'nin kendi dosyalarını (`.yolharitasi.toml`, `.yolharitasi/`, harita) taşımaz (MOT-BAS-58).
  Dal aracı deneyi (MOT-BAS-30a) düz git ile kapandı (K-0211).

## 29. Kokpit git düğmeleri: düğme kişinin onayıdır (F-0026, K-0030, K-0045)

- **Kural:** kokpitteki Commit et, Ana dala birleştir, Push et, Özel depo aç düğmeleri kişinin onayıdır. Eklenti önce `oneri`
  çıktısını onay penceresinde gösterir; kişi "Evet" derse `uygula` / `ac` çalışır. Düğme + onay penceresi = K-0030 (ana dalda
  commit kişide) ve K-0045 (push, depo açma kişide) için kişinin kendi kararı. Ajan bu komutların `uygula` / `ac` biçimini kendi
  başına çalıştırmaz; koşu ve alt ajan için push ve depo açma yasak kalır.
- **Komutlar:** `yh commit|birlestir|push oneri|uygula`, `yh depo oneri|ac`. `oneri` salt okur, ağaca yazmaz.
- **Sınırlar:**
  - Commit madde başına; sahipsiz dosya ayrıca sorulur; gizli dosya (`.env`, `credentials`, `*.pem`, `settings.local.json`)
    girmez.
  - Birleştirme düz `git merge --no-ff` (K-0130); gece dalının arşiv etiketi kalır.
  - Push force yok (`--force`, `--force-with-lease`, `--mirror`, `--delete` yok). Birleşmemiş gece dalı, uzak depo yokken ya da
    gönderilecek commit yokken Push kapalı, nedeni Türkçe yazılır. Uzak ileri sarılamazsa zorla gönderilmez.
  - Depo yalnız gizli açılır (`gh repo create --private`); `gh` yoksa adımlar yazılır, kurulmaz.
  - Sürücü canlıyken (koşu sürüyor) dört düğme de ret: ağaç paylaşılır.

## 30. Uzak makine: komut ve tam takım SSH ile ikinci makinede (F-0060, K-0266, K-0321)

- **Amaç:** ağır komut (test, Blender, GPU işi) ve sürücünün tam test takımı, SSH ile erişilen ikinci bir Windows makinesinde
  koşar. Seçim, harita, kayıt ve karar yalnız ana makinede kalır. Uzakta ajan koşmaz: ikinci makinede ajan işi ekip kipidir
  (§31, K-0321).
- **Tanım:** makineler kişinin `~/.yolharitasi/makineler.toml` dosyasındadır (`[[makine]]`: `ad`, `ssh`, `kok`, `cikti`,
  `yetenek`, `python`, `[makine.yuk]` eşikleri). Proje yalnız `[kos] makineler` ile açar; anahtar yoksa dosya okunmaz, davranış
  bit bit aynı. Depoda kişiye özel değer yok.
- **Tam takım:** `[kos] tam_takim_makine` ile sürücünün tam takımı o makinede koşar; olmazsa yerelde koşar, neden olaya yazılır.
- **Komut:** `yh uzak <makine> -- <komut>`: yerel HEAD uzağa `yh/uzak/<ad>` dalına itilir (force yok), uzakta ayrı iş ağacı
  açılır, komut orada koşar, tam günlük `<çıktı>/<ad>.log`, çıkış kodu + son satırlar geri gelir, iş ağacı kaldırılır.
  Yalnız commit'lenmiş HEAD gider; yerel ağaç, stash ve commit'siz iş gitmez.
- **Gizli bilgi kapısı:** itmeden önce HEAD ağacı taranır (`.env`, anahtar, gizlilik denetimi). Bulguda dal itilmez, kişiye
  sorulur; kişi onaylarsa `--gizli-izin`.
- **Yük koruması:** uzak makinede `surec` (örn. `blender.exe`) koşuyor, GPU sıcaklığı ya da pil eşiği aşılmışsa tam takım gitmez.
- **Eşleşme:** madde `makine::` / `gerek::` ile yetenek ister; `[kos] uzak_komut` kalıbı test komutunu uzağa yönlendirir.
- **Windows SSH tuzakları:**
  - Yalnız anahtar: `BatchMode=yes`, parola istenmez; anahtar yoksa hata verir, takılmaz. Yönetici hesapta anahtar
    `administrators_authorized_keys` dosyasındadır (kullanıcı `~/.ssh` değil).
  - Uzak kabuk PowerShell: betik `-EncodedCommand` (UTF-16LE base64) ile gider, tırnak / BOM / satır sonu sorunu olmaz.
    cmd.exe satır sınırı 8191: kodlu betik ≤ 7000 karakter.
  - Çıktıya `#< CLIXML` ilerleme gürültüsü karışır; süzülür.
  - Komut yalnız makinenin proje kökünde ya da çıktı klasöründe koşar; dışına çıkan dizin reddedilir.
  - Yollar `D:/proje` biçiminde (ileri eğik çizgi); sürücü harfi makineye özeldir.
- **Ortak bilgi kararı:** uzak makineye yalnız git ile itilen kod gider. Harita kasası, `hafiza/`, BEYİN, sorular ve plan
  yazımı uzağa gitmez ve uzaktan geri yazılmaz; uzak iş sonucu (çıkış kodu, günlük, dal) ana makineye döner, kayıt orada
  yazılır. İki makine aynı notu eşzamanlı yazmaz: tek yazar ana makine.

## 31. Ekip kipi: her makine bağımsız geliştirici (F-0067, K-0298, K-0321, K-0323)

- **Amaç:** ikinci makine (laptop) ya da başka geliştirici depoyu GitHub'dan klonlar; ana makineyi beklemeden, aynı haritada
  çakışmadan iş alır. Ajanın uzak makinede SSH ile koşturulması (§30 iş yuvası) bunun yerini almıştır; `yh uzak` ve tam
  takımın uzakta koşması kalır (K-0321).
- **Rol:** klona özel `git config yh.ekip ana|uye` (`yh ekip kip`); depoya girmez. Ayar yoksa koşu bit bit eskisi gibi.
  Makine adı `git config yh.makine`, yoksa bilgisayar adı.
- **Sahiplik:** `refs/yh/sahip/<id>` ebeveynsiz commit; `git push --force-with-lease=<ref>:` ile yalnız yoksa oluşur (atomik).
  Seçim uzak sahiplikleri sayar: aynı madde ve `sahiplik.cakisma` kuralı (aynı alan / ortak dosya). Başka makine önce
  davrandıysa sonraki maddeye geçilir. Sahiplik, madde `origin/<ana>`'da `[x]` / `[-]` görününce her makinece bırakılır;
  dönen madde hemen bırakılır. 24 saat güncellenmeyen sahiplik bayattır.
- **Bırakılmış iş (kişi isteği 2026-12-07, `ekip_terk.py`):** kişiye `--zorla` sorulmaz. Sahip makinenin nabzında koşu yoksa
  (ya da nabız 1 saattir susmuşsa) 30 dakikadan eski sahipliğin aynı alan / dosya engeli kalkar, madde öteki makinede kalır.
  2 saat iz yoksa ya da sahiplik bayatsa madde devralınır. İtilmiş ama birleşmemiş dalı olan iş hiç açılmaz.
- **Sıra zinciri (K-0323):** zincir = `ust::` alanı, yoksa üst madde; üstü olmayan madde kendi başınadır. Başka makinenin
  sahip olduğu maddenin zinciri ve ona geçişli bağlı (`dependsOn`) maddeler bu makineye kapanır. Sahip makine önce kendi
  zincirinin sıradaki işini alır (birleşmemiş işinin üstüne yürür); sırada P0 iş varsa o öne geçer.
- **Üye akışı:** seçimden önce çalışma ağacında harita notu (`yol-haritasi/**.md`) dışında değişiklik olmamalı; hazırlığın
  notlara yazdığı sıralama stash'le işin dalına taşınır (çakışırsa stash'te kalır). Kendi `[/]` maddesinin dalındaki yarım
  iş (zaman aşımı, kesilen sürücü) sayılmaz: aynı maddede sürer; başka dala geçilirse `yh yarim <id>` adlı stash'te
  kalır. Sürücü yalnız HEAD'deki motor değişince yeniden başlar, commit'lenmemiş değişiklikle değil. Dal `yh/<makine>/<id>`: `origin/<ana>`'dan, bu makinenin birleşmemiş
  işi varsa onun üstüne açılır ve `origin/<ana>` içine birleştirilir. Kapanışta commit, dal itilir, `gh pr create`
  (gh yoksa elle PR yolu yazılır).
- **Ana makine:** dal açmaz (ekip kipinde gece dalı da açılmaz). Biten her madde commit'lenir, `origin/<ana>` birleştirilip
  zorlamasız itilir (K-0322, K-0323): üye biteni hemen görür, sahiplik kalkar. `yh ekip al`: bekleyen ekip dalları,
  `merge-tree` ile çakışma; `sina`: birleşik hâl geçici iş ağacında test
  (`[ekip] sina = "etkilenen"`: yalnız bağlı testler + `[ekip] her_zaman` listesindeki depo çapı bekçi testleri,
  bağlı test yoksa tam takım; sıfır test geçti sayılmaz, `oto_al`
  yalnız koşup geçen dalı birleştirir); `birlestir`: `merge --no-ff`, `yh uret`,
  üretilen notlar commit'lenir.
- **Elle commit kapısı (S-0165):** ana makine ana dalı itmeden önce (`ana_it`, `oto_al`) bekleyen commit'lere bakar;
  `yh gece:` / `yh kos` / `yh ekip` önekli olmayan ve harita dışı dosya değiştiren varsa HEAD geçici iş ağacında
  sınanır (kip `[ekip] sina`, bağlı test yoksa tam takım). Kırıksa itilmez; aynı uç en çok iki kez sınanır, onarım
  commit'i yeniden sınatır.
- **Kendiliğinden eşitleme (`[ekip] oto_esitle`, kişi isteği 2026-12-06):** `yh ekip dinle` her turda, bu makinede
  koşu yoksa: ana dal `origin/<ana>`'nın gerisindeyse `--ff-only` ileri sarılır; üye, birleşmiş `yh/<makine>/*` dalında
  boştaysa ana dala döner; ana makine `oto_al`'ı koşu beklemeden de çalıştırır, 10 dakika dokunulmamış harita notlarını
  commit'ler, ileride olan ana dalı iter (`ana_it`, zorlamasız). Harita notu dışında kirli ağaca, birleşme ortasına dokunmaz.
  Tur `dinle`'den ayrı süreçte koşar (`yh ekip esitle`, kilitli): dal sınaması nabzı bekletmez. Tur başına en çok bir dal
  sınanır; birleşimden önce ağaç ve koşu yeniden denetlenir (kişinin yeni kodu notla commit'lenmez, koşu başladıysa durulur).
- **Boşta ve limitte (2026-12-08):** boşta bekleyen üye her turda `origin/<ana>`'yı dalına alır, yeni commit geldiyse beklemeden
  yeniden seçer (`ekip_kos.bosta_esitle`; kod değişikliği olan ağaca dokunmaz). Limit bekleyişi 5 dakikalık parçalardır: arada
  `oto_al`, vekil geçişi ve Durdur denetimi. Nabız `bekliyor` taşır (limit / soru / iş yok): panel boşta koşuyu "çalışıyor" göstermez.
- **Uzaktan başlatma (K-0323):** panel düğmesi ("Laptopta başlat" / "Ana bilgisayarda başlat", `yh ekip baslat MAKINE`)
  `refs/yh/istek/<makine>` ref'ini yalnız yoksa iter. Her makinede `yh-ekip-dinle` görevi (dakikada bir, `yh ekip dinle`;
  kurulum `yh ekip dinle --kur --onay`) isteği okuyup siler, koşu yoksa `kos devret --kip` ile başlatır; nabzını
  (`refs/yh/nabiz/<makine>`: koşu, kip, zaman) durum değişince ya da 10 dakikada bir iter, eşlerin nabzını
  `_durum/ekip_esler.json`'a yazar (panel buradan çizer; 3 dakikadan eski nabız "kapalı"). Kanal GitHub olduğundan makineler
  aynı ağda olmak zorunda değil. İstek yalnız kip taşır, komut taşımaz.
- **Başka makinenin sorusu (kişi isteği 2026-12-08, `ekip_cevap.py`):** kişi soruyu hangi makinedeyse orada cevaplar (panel,
  sohbet, telefon). Kararı yine yalnız sorunun sahibi (`soru_makine::`) yazar. Öteki makine cevabı `refs/yh/cevap/<sahip>/<madde>`
  ref'iyle iletir; sahip `yh ekip dinle` turunda uygular, sonra ref'i siler. Soru bu arada değiştiyse cevap uygulanmaz. Gönderen
  panelde soru "iletildi" diye cevaplananlara geçer. Vekil başka makinenin sorusunu cevaplamaz. Ref komut taşımaz.
- **Paylaşılan durum:** `_durum/`, `.yolharitasi/`, `.yh-is/` makineye özel, git izlemez. Harita notları `.gitattributes` ile
  iki sürücüye bağlıdır: `yh-uretilen` (Roadmap, SIMDI, Bitiş, Tanıtım: `yh:` bloğu bizimki, blok dışı kişi metni üç yollu)
  ve `yh-not` (alan, fikir, karar notları: madde birimleri üç yollu; yalnız bir yanda değişen o yandan alınır, iki yanda
  farklı değişen birim gerçek çakışmadır; kutu işareti ile başlık ayrı karşılaştırılır, `bulunan::` sayacı bizimki kalır). `ilerleme:` ön bilgisi ve `yh:` blokları bizimki kalır, `yh uret` yeniden yazar.
- **Kurulum:** `kur_kullanici.py --eksikleri-kur` makinede gerekenleri denetler, eksikleri tek tek sorup kurar (MOT-EKP-8).

## 32. Ekosistem: Yol Haritası × VAREZ ŞİRKET (F-0072–F-0081, K-0324–K-0329)

Ana ekosistem hedefi (kişi, 2026-12-05): bütün projeler, ajanlar, modeller ve iki Windows 11 bilgisayar tek beyin ve tek
yürütme motoru altında toplanır. Bu bölüm plandır; kod, servis, taşıma ve remote değişikliği `/yh-kos` maddelerinde yapılır.
Kategori `EKO`, FAZ başına bir fikir, bir alan, bir kilometre taşı.

- **Katmanlar:**
  - Yol Haritası = beyin: kayıt, plan, karar, grafik, indeks, koordinasyon, kokpit.
  - VAREZ = yürütme: ajanlar, modeller, kaynak (arbiter), skills, MCP, hooks.
  - Projeler kendi git depolarını korur. yh her projeye kurulmaz; projede yalnız hafif `.yolharitasi.toml` kimlik ve bağlantı bulunur.
- **Çalışma merkezi (K-0327):** `C:\VAREZ-SIRKET\` git deposu değildir; kökte `.git` olmadığı denetlenir.
  - `00-YOL-HARITASI\ROADMAP\` (bu depo)
  - `01-VAREZ-MOTORU\` (varez.git)
  - `02-PROJELER\<ad>\` (her biri kendi git'i)
  - `04-INDEKS\` (makineye özel, git dışı)
  - `80-SERVIS\gitea\`
  - `03-ORTAK-VARLIKLAR` ve `90-YEDEKLER` kopya olmaz: README, R-104 `C:\VAREZ\20-ciktilar` ve `C:\VAREZ_BACKUPS`'ı gösterir.
    Veri ve çıktı R-104 kökü `C:\VAREZ\`'de kalır.
  - İskelet (EKO-DSK-2a, ana makine): üst klasörler kuruldu, kökte `.git` yok. `00`, `01`, `02`, `04` boştur;
    içerik taşıma dalgalarıyla (EKO-DSK-3) ve indeksle gelir. `ROADMAP\` alt klasörü taşımada oluşur.
- **Beyin:**
  - Genel beyin metni `eko/beyin/GENEL.md` (≤150 satır). `C:\VAREZ-SIRKET\CLAUDE.md` onu gömülü taşır (başlıklar bir
    düzey aşağı), `@` ile içe aktarmaz: çalışma dizini dışına çıkan `@` onaysız projede ve `claude -p` işçisinde yüklenmez
    (EKO-BYN-7a ölçümü). Asıl kaynak GENEL.md; gömülü kopya elle güncellenir (korunan yol), ayrışmayı `yh eko beyin denetle` yakalar (EKO-BYN-13).
  - Her projenin kökünde tek kanonik CLAUDE.md (şablon + `yh eko beyin denetle`). `~/.claude/CLAUDE.md` ile tekrar yok.
  - BEYİN yalnız okunur (K-0012).
- **Kayıtlar:** `yol-haritasi/eko/*.toml`, sürümlü şemayla tutulur (`bicim = 1`): projeler, ajanlar, skills, MCP, hooks,
  modeller. Makineye özel yollar `~/.yolharitasi/makineler.toml`'da kalır. Kayıtta kişisel yol yok.
- **Grafik:** `eko/grafik.json` `yh uret` ile üretilir, elle yazılmaz.
  - Düğümler: ekosistem, proje, modül, dosya, ajan, skill, MCP, model, bilgisayar, görev, karar, sorun, sunucu, varlık.
  - İlişkiler: bağımlıdır, üretir, tüketir, çağırır, test eder, sahiptir, yapılandırır, ortak kullanır, etkiler, çakışabilir.
  - Tek sorun kimliği; etkilenen projede `yh fikir --motor` ile bağlı görev açılır.
- **İndeks:**
  - stdlib sqlite3, makineye özel, git dışı. Hash yalnız boyut ya da mtime değişince alınır; git diff ile artımlı yenilenir.
  - Katmanlar: 0 ekosistem, 1 proje (`yh katman`), 2 modül, 3 dosya / sembol, 4 tam içerik.
  - Okuma ölçümü PostToolUse hook günlüğünden gelir. Vektör veritabanı ancak ölçüm yetersiz derse değerlendirilir.
- **Git (K-0326, K-0329):**
  - Sağlayıcı arayüzü: `github` (gh, bugünkü davranış) ve `gitea` (REST v1, urllib; Forgejo da uyar). `[git] saglayici`
    yoksa davranış bit bit aynı.
  - Gitea masaüstünde Windows servisi (`sc.exe`): SQLite, HTTP 3000 ve yerleşik SSH 2222. Güvenlik duvarı yalnız laptop ve
    yerel adrese açılır; port yönlendirme yok, internete açık değil. Forgejo 2024'te Windows desteğini bıraktığı için seçilmedi.
  - GitHub push aynasıdır; sınırlı token'ı kişi bir kez Gitea'ya girer, token Git'e yazılmaz. `origin` en son ve kişi onayıyla
    Gitea'ya döner (EKO-GIT-4d); eski URL `github` adıyla kalır.
  - `refs/yh/*` (sahip, nabız, istek) Gitea'da yarış testiyle sınanır. Force push, `--mirror` ve uzak dal silme yok.
  - Canlı `.git` klasörü Drive, Google One ya da Syncthing ile eşitlenmez; yedek `gitea dump` zip'idir.
  - **Hesap ve SSH (EKO-GIT-4a):** Gitea'da tek kişi hesabı; kayıt kapalı (app.ini). API token'ı `GITEA_TOKEN` ortam
    değişkeninde ya da Windows Kimlik Yöneticisi'nde; token Git remote'a yazılmaz. SSH anahtarı makine başına bir adet,
    Ed25519: desktop `~/.ssh/id_gitea_desktop`, laptop `~/.ssh/id_gitea_laptop`. Her makinenin `~/.ssh/config`:
    `Host gitea` → `HostName <desktop-LAN-IP-ya-da-localhost>`, `Port 2222`, `User git`, `BatchMode yes`,
    `IdentityFile ~/.ssh/id_gitea_<makine>`. Remote URL her iki makinede aynı: `git@gitea:<kullanici>/yol-haritasi.git`;
    SSH config host takma adı IP'yi makineden makineye çözer (desktop'ta `localhost`, laptop'ta desktop LAN IP'si).
    Public key Gitea UI → Settings → SSH Keys; özel anahtar Git'e yazılmaz, klona dokunmaz.
  - **Laptop katılımında git kimliği (EKO-GIT-18):** sırayla:
    1. Laptop kendi SSH anahtarını üretir: `ssh-keygen -t ed25519 -f "$HOME\.ssh\id_gitea_laptop"`.
    2. `.pub` içeriği Gitea hesabına eklenir (Settings → SSH Keys).
    3. Uzak `ssh://git@10.77.0.1:2222/<kullanici>/yol-haritasi.git` adresine gider; `~/.ssh/config`'te `Host gitea`
       (`HostName 10.77.0.1`, `Port 2222`) varsa kısa yazımı `git@gitea:<kullanici>/yol-haritasi.git` aynı yeredir.

    `GITEA_TOKEN` yalnız PR API'si içindir; git itmesi ve çekmesi token'ı değil bu SSH anahtarını kullanır.
  - **Özel depolar:** görünürlük `private`; kayıt kapalı olduğu için yalnız hesap sahibi erişir.
  - **ROADMAP aktarımı (EKO-GIT-4b):** Gitea'da boş özel depo oluşturulur (`yol-haritasi`). `git push gitea --all --tags`
    ile tüm dallar ve etiketler; ardından `refs/yh/*` ayrıca `git push gitea 'refs/yh/*:refs/yh/*'` ile itilir. Force
    push yok; iki tarafta `main` SHA ve toplam ref sayısı eşit olmalı. `origin` değişmez (GitHub'da kalır); Gitea
    `gitea` adıyla ikinci uzak olarak eklenir (`git remote add gitea git@gitea:<kullanici>/yol-haritasi.git`).
  - **GitHub push aynası (EKO-GIT-4c):** Gitea, her push sonrasında içeriği GitHub'a otomatik iletir; GitHub yedek
    aynasıdır. Kurulum: GitHub'da `repo` kapsamlı PAT oluşturulur (ince token, `contents:write` + `metadata:read`);
    Gitea UI → Depo Ayarları → Aynalar → Push Aynası → `https://github.com/<kullanici>/yol-haritasi.git`, kullanıcı
    adı ve token girilir. Token Gitea veritabanında tutulur, `.git/config`'e ya da ortam değişkenine yazılmaz.
    Senkronizasyon aralığı 8 saat (ya da el ile "Şimdi Eşitle"). Force push ve dal silme Gitea push aynası
    tarafından reddedilir (Git sunucu kancası: `update` kancası `--force`'u engeller). Ayna başarısız olursa Gitea
    UI'da kırmızı rozet çıkar; yerel çalışma etkilenmez. Doğrulama: `git ls-remote origin` ile `git ls-remote gitea`
    `main` SHA'sı eşit olmalı.
  - **Origin geçişi (EKO-GIT-4d):** EKO-GIT-4c doğrulandıktan (ayna çalışıyor, SHA eşit) sonra her iki makinede
    sırayla: `git remote rename origin github` → `git remote rename gitea origin`. Gitea birincil uzak, GitHub
    yedek ayna olur; klon URL'si değişmez, `~/.ssh/config` host takma adı çözer. `.yolharitasi.toml`'e
    `[git] saglayici = "gitea"` eklenir. Doğrulama: `git remote -v` → `origin` Gitea SSH URL'si,
    `github` GitHub HTTPS URL'si; `git ls-remote origin main` Gitea'ya ulaşır.
- **İki makine:**
  - desktop (rol `ana`): entegrasyon ve ana dal.
  - laptop (rol `uye`): kendi klonu, `yh/<makine>/<id>` dalı ve PR ile çalışır.
  - Ekip seçimi `makine::` / `gerek::` alanına uyar (madde ya da üstü; EKO-GIT-5a). Bir makine düşerse öbürü sürer.
- **C diski:**
  - Önce yalnız metadata envanteri (içerik okunmaz). Manifest R-104 `tasima` biçimiyle uyumlu.
  - Taşıma sırası: yedek → doğrula → robocopy → hash → yol düzelt → çalıştır → test → git log eşit.
  - Eski kaynak yerinde kalır; silme her zaman ayrı kişi onayı. Junction ve symlink görülürse durulur; path traversal reddedilir.
- **Model ve donanım:** VAREZ arbiter yeniden yazılmaz, adaptörle okunur. `eko/modeller.toml` sha256 ile tutulur; indirmeden
  önce katalog sorgulanır. Laptop yerel kopya tutabilir. Sürekli servis yok.
- **Kokpit (K-0328):**
  - extension.js modüllere bölünür (build yok). Paneller sabit kimlik ve sürümlü şema (`panel.v1`) taşır; yerleşim göçü
    eski düzeni bozmaz.
  - 12 Türkçe sekme: Genel Bakış, Bilgisayarlar, Projeler, Ekosistem Haritası, Dosya Merkezi, Ajanlar ve Çıktılar,
    İş Listesi, Git / Ortak Depolar, Bilgi ve Kararlar, Skills / MCP / Hooks, Modeller, Ayarlar.
  - Paneller dockview ile, grafik cytoscape.js ile (ikisi MIT, sabit sürüm, gömülü), Dosya Merkezi VS Code TreeView ile yapılır.
  - Ajan çıktıları R-104 `katalog.db` `dosya.ajan` ve koşu kayıtlarından okunur. Uzak dosya makine etiketiyle gösterilir.

### Fazlar ve makine dağılımı

Kilometre taşları sıralı kapılıdır (`kapi: sirali`): küçük `sira`lı kilometre bitmeden büyüğü başlamaz, eşit `sira`
birbirini beklemez. Eski v0.1 ve v1.0 taşları `sira` 7 ve 8'e kaydı; görevleri silinmedi.

| Faz | Alan | Fikir | sira | desktop | laptop |
|---|---|---|---|---|---|
| 0 Keşif ve ana plan | EKO-KSF | F-0072 | 1 | hepsi (salt okunur) | — |
| 1 Ortak Git altyapısı | EKO-GIT | F-0073 | 2 | hepsi | — |
| 2 Laptop katılım kapısı | EKO-KTL | F-0074 | 3 | 1, 4 | 2; 3 ikisi |
| 3 Ortak sözleşmeler ve çekirdek | EKO-CKR | F-0075 | 4 | 1–3 | 4–5 |
| 4 Ortak beyin ve beceriler | EKO-BYN | F-0076 | 5 | 1, 3 | 2, 4 |
| 5 Bilgi indeksi ve token | EKO-IDX | F-0077 | 5 | 1–3, 5 | 4 |
| 6 C diski ve fiziksel düzen | EKO-DSK | F-0078 | 7 | 2–4 | 1 |
| 7 Profesyonel kokpit | EKO-KPT | F-0079 | 5 | 8 | 1–7 |
| 8 VAREZ tam entegrasyon | EKO-VRZ | F-0080 | 5 | 1, 2, 3b, 4, 6 | 3a, 5 |
| 9 Ortak doğrulama ve teslim | EKO-DOG | F-0081 | 6 | 6; 1–5 ikisi | 1–5 ikisi |

- **Laptop kapısı:** EKO-GIT-7b katılım kartı şablonunu hazırlar. EKO-KTL-1b gerçek değerlerle kartı üretir; kartın ilk
  satırı "LAPTOP KATILIMI HAZIR — İKİNCİ WINDOWS 11 BİLGİSAYARDA `/yh-kos` BAŞLAT." Laptopta `/yh-kos` bu noktada başlar
  (EKO-KTL-2a). Paralel geliştirme EKO-KTL-3c (`yh eko kapi laptop`) geçip FAZ 2 kilometresi kapanınca açılır.
- **Dosya kümeleri:** masaüstü `motor/yolharitasi/eko/*`, laptop `eklenti/` ve `harita/`. Ortak dosya (`cli.py`) için
  `sahiplik.cakisma` iki makineye aynı anda vermez.
- **Bağlar:** EKO-GIT-2a ← MOT-EKP-5a; MOT-EKP-6b ← EKO-KTL-3c; EKO-CKR-1b ← MOT-DZN-2c. EKO-IDX-1b, YAY-HER-13 ile aynı
  ölçüm yöntemini kullanır (bağımlılık değil).
- **Ekleme rehberi:** yeni proje, model, ajan ve özellik ekleme adımları EKO-DOG-6a ile buraya yazılır.
