# Başlangıç hattı (`yh hat`, TASARIM §25)

Yeni projede plan bitmeden kod yok. Başlangıç: `yh init` → `yh hat kur` (alan verilmezse boş projede `YON-PLN Proje planı`
alanı açılır, tek alan varsa o kullanılır; MOT-BAS-62) → `yh hat durum`. `yh hat kur [--alan <KAT-ALAN>]` aşamaları sıralı madde olarak açar; `yh hat durum` sırayı ve kod
kapısını gösterir. Her aşama bir soru turudur: önce süzgeç (`yh sor --kisiye … --dugum <aşama ID>`), SOR gelenler tek turda, cevap
`yh cevap` ya da `yh karar`. Aşama kanıtla kapanır (`yh bitti <ID> --kanit "kişi: …"` ya da dosya / karar kimliği).

## amac: amaç ve kapsam (ilk aşama)

Notta / sohbette yazanı sorma; aşağıdaki altı başlıktan eksik olanı sor. Tur başına en çok 4 soru, önerili (MOT-BAS-75a):
eksik başlık 4'ten çoksa sıra numarası küçük olanlar bu turda, kalanı sonraki turda. Başlık sayısı soru sınırını açmaz.

1. **Amaç:** tek cümle, "kim için, ne işe yarar". Ürün amacını çıkar, kişiye doğrulat.
2. **Hedef kullanıcı:** kim kullanacak, nerede (masaüstü, telefon, başlık …).
3. **Kapsam dışı:** yapılmayacaklar listesi (en az 2 satır; yoksa öner).
4. **Kısıtlar:** süre (son tarih, haftada kaç saat), donanım / platform (makine, cihaz, işletim sistemi), bütçe (ücretli
   servis, kredi), yasal (lisans, kişisel veri, mağaza kuralı). Tek soruda dört alt başlık; yazılı olan atlanır, "yok" da cevaptır.
5. **Var olan malzeme:** not, prototip, tasarım / görsel, eski kod ya da depo. Varsa yolu sorulur; plan ondan kurulur, sıfırdan
   değil. Eski kod varsa yarım proje yolu (`yh yarim`) önerilir.
6. **Kilometre taşları + MVP:** 2–5 ara hedef; ilki MVP. Her biri:
   `yh kilometre "M1 <kısa hedef>" --hedef "<bir cümle>" --bitti "<sınanabilir ölçüt>" --sira 1 --kapi sirali`
   (`--kapi sirali`: önceki kilometre bitmeden sonrakinin maddesi başlamaz; paralel ise `serbest`).
   Ölçüt bir komutla sınanabiliyorsa `--dogrulama "<komut>"` ekle: son madde kapanınca kilometre `yh kilometre dogrula
   <ad>` ile geç / koşullu / kal kapısından geçer.
   Kişi `--bitti` ölçütü vermezse ölçülebilir ölçüt öner (sayı, süre ya da sınanabilir durum: "3 ekran açılıyor", "test
   10/10", "giriş 2 sn altında"); "iyi çalışsın" gibi ölçülemeyen ölçüt yazılmaz. Kişi öneriyi onaylar ya da düzeltir (MOT-BAS-75b).

**Tur sonu açık uçlu soru (MOT-BAS-75b):** her turun sonunda tek açık uçlu soru: "Atlanan, söylemediğin bir şey var mı?".
Seçenek sunulmaz; 4 soru sınırına dahil, tur 4'ü dolduruyorsa sondaki başlık sonraki tura kalır. Notta / sohbette yazanı
tekrar sorma süzgecinden geçer. Cevap `yh karar --konu amac`; "yok" cevabı karar açmaz.

Çıktı: amaç, kapsam dışı, kısıtlar ve var olan malzeme `yh karar` (hepsi konu `amac`; ayrı konu yok), kilometre notları
`kilometre/`. Kanıt: karar kimlikleri + kilometre sayısı (değişmedi).

**Şablon önerisi sorusu (MOT-BAS-138a):** hat kurulurken ve `yh hat skill`'de motor `[proje] amac`, amaç kararları ve
başlıktaki izlere bakar. Başka bir şablon açıkça öndeyse kişiye tek soru yazar: "Proje şablonu hangisi olsun?" (öneri ve
gerekçesi, şıklar: önerilen, şimdiki). İz zayıfsa ya da iki şablon eşitse sorulmaz; proje başına bir kez sorulur. Soru açık
`amac` (yoksa `skill`) aşamasına bağlanır; o aşamada başka soru bekliyorsa sonraki çağrıya kalır. Sen ayrıca sorma.
Cevap `yh cevap <aşama ID> "<şablon>"` (ilk sözcük şablon adı). Sonraki aşama komutunda uygulanır: `.yolharitasi.toml`
`sablon` değişir, eksik kategori notları açılır, bitmemiş aşama başlıkları yeni şablonunkine döner (elle değiştirilen
kalır). Şimdiki şablon seçilirse ya da cevap şablon adı değilse hiçbir şey değişmez.

## skill: ön skill kontrolü (ikinci aşama)

1. `yh hat skill [--sorgu "<İngilizce anahtar sözcükler>"]`: proje `.claude/skills`, `~/.claude/skills` ve eklenti önbelleğindeki
   SKILL.md'leri tarar, sorguyla eşleşenleri puanlar. Sorgu yoksa `amac` kararları kullanılır; skill açıklamaları çoğunlukla
   İngilizce olduğundan sorguyu İngilizce ver.
2. Çıktıdaki `npx skills find` komutu ağa çıkar ve paketi indirir: `[arastirma] ag = sor` ise önce kişiye sor, `kapali` ise atla.
3. Kurulu olan kullanılır, kurulmaz. Eksik aday için süzgeç: `yh sor --kisiye "Şu skill kurulsun mu: <ad>?" --dugum <aşama ID>`.
   Kurma kişinindir.
4. Aynı çıktı araç aşamasını da verir (MOT-BAS-71e): profil satırı + ekle önerileri ve nereye yazılacağı. Kapatma önerisi varsa
   `yh arac denetle` ile görülür; yarım zincirle aynı yol (bkz. Araç denetimi).

Kanıt: kişiye sorulduysa `kişi: kur <ad> | kurma`; eksik aday yoksa `yh hat skill` çıktısındaki kapanış satırı
(`ölçüm: N kurulu skill, eşleşen M · kullanılır: <ad> · aday yok`). `skill: …` diye başlayan kanıt tanınmaz.

## benzer: benzer yazılım (üçüncü aşama)

1. `yh hat benzer`: aşamaya fikir kartı bağlar (`fikir:: F-NNNN`). Kart yoksa amaç kararlarından açar (boyut L, en az 5 depo);
   varsa durumunu söyler. Kartı fikir merdiveniyle doldur (`reference/fikir.md`): iç tarama, dış tarama, seçilen yol.
2. Kapalı benzer program varsa tersine mühendislik yalnız **önerilir**: süzgeç `--tur tersine`, kişi karar verir. Yasal kopya,
   kod kopyalanmaz.
3. `yh fikir dogrula F-NNNN`; kart kanıtlı olunca `yh hat benzer` kapanış komutunu verir (`--kanit "fikir: F-NNNN kanitli"`).
   `fikir:` kanıtı kartın durumuyla denetlenir: kanıtlı (ya da yerleşmiş) değilse madde kapanmaz.

## indirme: indirme listesi (dördüncü aşama)

1. Amaca ve benzer kartına göre gereken dosya / paket / model / depo listesini çıkar; kişiye tek turda sor. Her biri:
   `yh hat indirme ekle "<ad>" --tur paket|model|dosya|depo --adres <URL | paket@sürüm>`. Madde açılır, onay sorusu
   kişiye gider (`[?]`; önceki karar yerine geçmez). Hiç yoksa: `yh bitti <aşama ID> --kanit "kişi: indirme gerekmez"`.
2. Cevap: `yh cevap <ID> "indir"` ya da `"indirilmesin"` (istenmeyen kapanışta iptal edilir; elle `yh iptal` gerekmez).
3. `yh hat indirme`: liste ve her kaydın sıradaki adımı. Onaylı dosya `yh yer indirme <ID>` klasörüne iner (başka yer
   reddedilir); indirilen kod çalıştırılmaz ve kurulmaz, Python ile okunacaksa `-I`.
4. `yh hat indirme kaydet <ID> --yol <dosya | klasör>`: sha256 + bayt ölçülür, `olcum::` yazılır; madde kapanmaz (ilk
   kayıt aşamayı erken bitirmesin). Paket: `--kanit "ölçüm: <ad> <sürüm> kurulu"`.
5. `yh hat indirme kapat`: kapanış toplu (kararlar gibi). Kaydedilenler ölçüm kanıtıyla kapanır, istenmeyenler iptal
   edilir, aşama biter; cevapsız ya da ölçülmemiş kayıt varsa hiçbirine dokunulmaz. Sonra `indirme ekle` reddedilir.

## dallar: ana dallar (beşinci aşama)

Ana dal = kategori + ilk alan notu (`KAT-ALAN`). Şablon önerir, Claude projeye göre ekler / çıkarır, kişi tek turda onaylar.

1. `yh hat dallar`: liste ve onay durumu; boşsa şablon önerileri (`[[dal]]`: UI-BRK UI-UX ve Brandkit, BE-CEK Çekirdek,
   ALT-DIL Altyapı ve dil, TST-OLC Test ve ölçüm; `donanim-3b`: MOD-GEO, URE-BAS, BET-ARC, OLC-KON). `yh hat dallar ekle
   --sablon` hepsini ekler (var olan alan atlanır).
2. Projeye göre: `yh hat dallar ekle "<ad>" --kod KAT-ALAN --amac "<bir cümle>"`. Kategori projede yoksa
   `--kategori-ad "<ad>"` (ör. donanım projesinde `DON-ELK` + `Donanım`). Gereksiz öneri `yh iptal <ID> --neden …`.
3. `yh hat dallar sor`: bütün liste tek soruda kişiye (aşama `[?]`, her zaman sorulur). Cevap `yh cevap <aşama> "onayla"` ya da
   değişiklik; değişiklikte listeyi düzelt, yeniden `sor`. Onaydan sonra liste değişirse onay geçmez.
4. `yh hat dallar uygula`: yeni kategori `.yolharitasi.toml`'a (`[[kategori]]`, proje listesi yoksa şablonunki de) + kategori
   notu; her dal için alan notu (`Amaç:` satırıyla). Öneriler `kişi: onay K-NNNN` kanıtıyla kapanır, aşama kendiliğinden.

## kararlar: önerili kararlar (altıncı aşama)

Şablon konuları (`[[hat_karar]]`): dil, altyapi, tasarim; dallardan çıkan projeye özgü konu da eklenir.

1. `yh hat kararlar`: konular ve durumu; eksik konu için hazır komut. Öneriyi amaç, benzer kartı, indirme listesi ve dallara
   göre kur: en çok 3 seçenek, önerilen önde, tek cümle gerekçe.
2. `yh hat kararlar ekle <konu> --soru "…" --secenek A --secenek B --oneri A --gerekce "…"`: süzgeçten geçer. Aynı konuda
   önceki karar varsa sorulmaz (CEVAP), yoksa madde `[?]` ve cevap `yh cevap <ID> "<seçim>"` (konu karara geçer).
3. Tasarım: brandkit izi (`marka`, `brand`, `design-system`, `tokens` adlı dosya / klasör ya da `[tasarim] brandkit`) varsa
   önce oku, öneri ona uysun. Yoksa `yh hat kararlar istem`: amaçtan 3 tasarım yönü istemi; çıktıyı kişiye göster, sondaki
   `YÖN n` satırlarını `yh hat kararlar yon --secenek "…" ×3 --gerekce "…"` ile tek soruya çevir (öneri ilk yön).
   Kişi seçince `yh hat kararlar brandkit --renk ana=#hex [--renk vurgu=#hex …] [--yazi baslik=… --yazi govde=…]
   [--olcu kose=8]`: istemdeki paletten `tasarim-dili/` altına tokens.json + theme.css + BRAND.md (yön kararı okunur).
   Kurulu tasarım skill'i (ui-ux-pro-max, brandkit) varsa üretimi ona devret: `yh hat kararlar devir [--yol]` istemini
   skill'e ver; bitince `yh hat kararlar dogrula [--yol]` (dosyalar, DTCG, iki temada kontrast ≥ 4.5). Geçmezse skill düzeltir.
   Yön satırında boş tarif sözcüğü (temiz, modern, şık, minimal; ekli biçimleri de) varsa `yon` reddeder; somut özellik yaz.
   Ad değiştir testi: ürünün adı başka ürünün adıyla değişince yön yine uyuyorsa ürüne özgü değil (MOT-BAS-72d).
   Arayüz yazıldıkça `yh hat kararlar iz [--yol]`: yapay görünüm izleri `dosya:satır`, ağır / hafif / temiz. Düzeltmeyi yh
   yapmaz: kurulu tasarım skill'i (unslop, ui-ux-pro-max, brandkit) varsa liste ona devredilir, yoksa elle; ikisi de çıktıdaki
   `yh sor` onayıyla. Temiz ekran değiştirilmez. Yarım hatta `yh yarim yapi` arayüz dosyası varsa derece satırı ekler.
4. Gereksiz konu: `yh hat kararlar gec <konu> --neden "…"`.
5. `yh hat kararlar kapat`: bütün konular cevaplıysa hepsini birlikte kapatır (`kişi: karar K-NNNN`), geçilenleri iptal eder.
   Konular tek tek kapanmaz: aşama erken biterdi.

## planlar: faktör planları (yedinci aşama, F-0031)

Faktör tablosu şablondan (`[[faktor]]`: mimari, teknoloji, backend, uiux); her plan `planlar/<faktör>.md`, ortak bölümler
(`faktor_bolum`: Bağlam, Seçenekler, Karar, Yapı, Riskler, Açık sorular).

1. `yh hat planlar`: faktörler, plan dosyası, dolu bölümler, onay durumu ve sıradaki komut.
2. `yh hat planlar ekle --sablon` (ya da `ekle <faktör>`): faktör maddesi açar (`faktor::`). Gereksiz faktör:
   `yh hat planlar gec <faktör> --neden "…"`.
3. `yh hat planlar taslak [<faktör>]`: plan dosyasını boş bölümlerle yazar; var olanın üstüne yazmaz. Bölümleri amaç, benzer
   kartı, kararlar ve dallardan doldur; boş bölüm kaynak olmaz. Yarım projede önce `yh hat planlar yarim [mimari|backend]`:
   `yh yarim mimari / backend / yapi` bulguları boş bölümlere yazılır (var olan `Bağlam`'da; her bulgu `var olan · öneri ·
   değişim maliyeti` satırı `Seçenekler` / `Yapı` / `Riskler`'de). `Karar`, dolu bölüm ve onaylı plan dokunulmaz.
4. `yh hat planlar sor`: bütün planlar tek soruda kişiye (her zaman kişiye); aşamaya `imza::` yazılır. Onaydan sonra plan
   gövdesi değişirse onay geçmez (`degisti`), yeniden sor.
5. `yh hat planlar uygula`: onaylıysa her plan dosyasının ön bilgisine `imza:` (gövde özeti) ve `onay: K-NNNN` yazılır,
   maddeler `kişi: onay K-NNNN · dosya: …` kanıtıyla kapanır, geçilenler iptal; aşama kendiliğinden kapanır. Hepsi geçildiyse
   onay gerekmez, aşama geçilir. Onaylı planın dolu bölümleri `yh hat maddeler sor`da dal maddelerine `kaynak::` olur.

## test: test stratejisi ve bitti tanımı (sekizinci aşama)

Komutlar, bitti tanımı, kanıt biçimi ve test iskeletinin yeri tek onayla yazılır; iskelet kod kapısı açılınca ilk iştir.

1. `yh hat test`: komutlar, bitti tanımı, kanıt biçimi, iskelet yeri ve onay durumu. Boşsa öneriler: projede bilinen komut
   (`[tarif]`, profil, geçen doğrulama) önde, eksik ad şablonun `[[test_komut]]` listesinden `dil` kararına göre.
2. `yh hat test ekle --sablon` önerileri ekler; projeye göre `yh hat test ekle <ad> --komut "…"` (ad `[tarif]` anahtarı:
   test, lint, tip, bicim …). Gereksiz öneri `yh iptal <ID> --neden …`; komutu değiştirmek için önce iptal.
3. Bitti tanımı ayarın / şablonun tanımıdır; projeye özgüyse `yh hat test tanim "<madde>; <madde>"`. Kanıt biçimi motorun
   kabul ettiğidir (`test N/N`, commit SHA, `ölçüm … sayı`, `dosya: yol`, `kişi: …`), soruda gösterilir.
4. `yh hat test sor [--alan KAT-ALAN]`: hepsi tek soruda kişiye (aşama `[?]`, her zaman sorulur). İskelet alanı verilmezse ilk
   `TST-` alanı (dallar aşaması açar), yoksa hattın alanı. Onaydan sonra komut, tanım ya da iskelet yeri değişirse onay geçmez.
5. `yh hat test uygula`: komutlar `.yolharitasi.toml` `[tarif]`'e (öteki anahtarlar kalır), projeye özgü tanım `[bitti] tanim`'e;
   test iskeleti maddesi açılır (`iskelet:: test`, `oncelik:: P0`, her komut `dogrulama::`): kod kapısı açılınca imleç önce onu
   önerir, komutlar geçmeden kapanmaz. Komut maddeleri `kişi: onay K-NNNN` kanıtıyla kapanır, aşama kendiliğinden.

Düzen aşamasının CLAUDE.md taslağı `[tarif]` komutlarını buradan alır.

## guvenlik: kurulum güvenlik taraması (dokuzuncu aşama, MOT-BAS-38a)

Kişiye sorulmaz: motor işi. Açık kurulumda bulunur, yolda kaybolmaz (F-0030).

1. `yh guvenlik tara`: proje taranır (`backend.py`: git'teki gizli dosya, kodda gizli bilgi, SQL dize birleştirme, `.gitignore`
   dışında kalan gizli dosya). Her yeni açık bu aşamaya `guvenlik` sorunu olarak yazılır; gizli değerin kendisi yazılmaz, yalnız
   tür ve dosya:satır. Ciddiyet: git'te gizli dosya ve biçimli anahtar (AWS, GitHub, özel anahtar …) `kritik`; parola ataması
   ve SQL birleştirme `yuksek`; `.gitignore` dışında gizli dosya `orta`.
2. `kritik` açık aşamayı durdurur (`[!]` + P0 çözüm maddesi): düzelt, `yh kapat <S-…>`, yeniden `yh guvenlik tara`. Öteki
   ciddiyetler yalnız kayıttır, iş sürer (`yh guvenlik liste`).
3. Tarama aynı başlıklı açık sorunu (backend adımının açtığı `engel` de) çoğaltmaz: var olanı günceller (tür `guvenlik`,
   ciddiyet, `Güncel:` satırında son yerler); kapanmış açık geri gelirse yeni kayıt olur (gerileme).
4. `yh hat guvenlik`: son tarama ve sıradaki adım. Kritik açık yoksa:
   `yh bitti <aşama ID> --kanit "ölçüm: guvenlik tara N açık, kritik açık 0"`.
5. `--dugum <ID>` açıkları başka maddeye bağlar (hat yoksa gerekir); `--kuru` yalnız gösterir, kaydetmez.
6. Yarım projede (MOT-BAS-38c) tarama zincirin adımıdır: `yh guvenlik tara --tur --dugum <ID>` (araç denetiminden sonra,
   boşluktan önce). Kritik açık varken adım kaydolmaz, `yh yarim --hepsi` burada durur; düzelt, `yh kapat`, aynı komut.

## hesap: hesaplar, maliyet, gizli bilgi, lisans (onuncu aşama)

Hepsi tek onayla, her zaman kişiye (§8). Gizli bilginin değeri hiçbir yere yazılmaz, `.env` okunmaz.

1. `yh hat hesap`: kalemler, ücretli olanlar, gizli adlar, `.env` git dışı mı, örnek env'de kalemsiz adlar, lisans ve onay
   durumu. Boşsa kontrol listesi (hesap, anahtar, barindirma, servis, alanadi); projede hiçbiri yoksa kalem açılmaz.
2. `yh hat hesap ekle "<ad>" --tur <tür> --maliyet "0 | 20 USD/ay" [--gizli AD_1,AD_2]` (ad BÜYÜK_HARF; `AD=değer` reddedilir).
   Değiştirmek için önce `yh iptal <ID>`.
3. `yh hat hesap lisans <SPDX|kapali>` (zorunlu; öneri MIT ya da var olan lisans dosyasınınki).
4. `yh hat hesap sor`: tek soruda kişiye (aşama `[?]`); onaydan sonra kalem ya da lisans değişirse onay geçmez.
5. `yh hat hesap uygula`: eksik adlar `.env.example`'a, `.env` `.gitignore`'a (git dışı değilse), lisans `[proje] lisans`'a;
   lisans dosyası yoksa (kapalı değilse) `iskelet:: lisans` maddesi açılır. Kalemler `kişi: onay K-NNNN` kanıtıyla kapanır.

## risk: risk ve deneme (on birinci aşama)

Cevabı bilinmeyen teknik soru (sürüm uyumu, başarım, dış API, gerçek veri, iki aday arasında seçim) kod planına girmeden önce
küçük denemeyle (spike) cevaplanır. Deneme maddeleri aşamanın altındadır, kod kapısına takılmaz. Deneme kodu atılır (geçici
klasör), ürün koduna girmez; ürün kodu sonucun kararıyla `maddeler` aşamasında planlanır.

1. `yh hat risk`: denemeler, ölçütleri, süreleri, kararları. Boşsa kontrol listesi (uyum, basarim, entegrasyon, veri, secim);
   kararlar, dallar ve indirmeler gözden geçirilir.
2. `yh hat risk ekle <konu> --soru "…" --olcut "neyi görünce evet" [--sure 30dk|2sa|1g]`: konu tek sözcük, süre zaman kutusu
   (varsayılan 1g). Süre biterse sonuç olduğu gibi yazılır (ör. "hayır: B adayına geç").
3. Denemeyi yap, `yh hat risk sonuc <ID> --karar "evet: X kullanılır" --kanit "ölçüm … sayı | test N/N | dosya: yol | SHA"`.
   Yalnız `kişi:` kanıtı reddedilir. Sonuç karar notu olur (`kaynak: deneme`, konu = deneme konusu), madde kanıt + karar ile
   kapanır, son deneme aşamayı kapatır. Sonuç önceki bir kararı (dil, altyapı) bozuyorsa `yh sor --kisiye … --dugum <ID>`.
4. Deneme gerekmiyorsa `yh hat risk yok --neden "…"`: süzgeçten (otonom kapsam yoksa kişiye, aşama `[?]`). Onaydan sonra
   `yh hat risk kapat`; kişi "deneme ekle" derse `ekle` ile sürer.

## maddeler: alt dallar ve maddeler (on ikinci aşama)

Ana dal sırayla: bir dalın ağacı kurulur, kişi onaylar, sonra sıradaki dal. Alt dal = dal notunun üst düzey maddesi (`1`),
madde = altındakiler (`1a`).

1. `yh hat maddeler ac`: `dallar` aşamasında onaylanan her dal için aşamanın altına sıralı onay maddesi açar (`altdal::`,
   öncekine bağımlı). Dallar aşaması yoksa `--kod KAT-ALAN,…`. Sonradan gelen dal yeniden `ac` ile zincirin sonuna eklenir.
2. `yh hat maddeler`: dallar, sıradaki dalın ağacı ve sıradaki adım. Ağacı amaca, kararlara ve kilometrelere göre kur:
   `yh ekle <KAT-ALAN> "<alt dal>" --kilometre <taş>`, `yh ekle <KAT-ALAN> "<madde>" --ust <alt dal ID> [--dependsOn <önceki>]`.
   Alan notunda `kilometre:` yoksa her alt dal `--kilometre` (tam ad ya da `M1` gibi tekil önek) ile taşa bağlanır; madde taşı
   üstünden alır. Bağlanmayan ağaçta plan sonunda kilometre ilerlemesi 0/0 görünür.
3. `yh hat maddeler sor`: sıradaki dalın bütün ağacı tek soruda kişiye (madde `[?]`, her zaman sorulur); sorulan ağacın imzası
   `imza::` olarak yazılır, soy ağacı yenilenir ve Obsidian adresi verilir. Sonraki dal öncekinden önce sorulmaz.
4. Cevap `yh cevap <ID> "onayla"` ya da değişiklik; değişiklikte ağacı düzelt (`yh ekle` / `yh iptal`), yeniden `sor`. Onaydan
   sonra ağaç (madde ya da başlık) değişirse onay geçmez.
5. `yh hat maddeler kapat`: onaylı dalı `kişi: onay K-NNNN · N alt dal, M madde` kanıtıyla kapatır, sıradaki dala geçer. Son dal
   kapanınca aşama kendiliğinden biter ve Obsidian `Harita.canvas`'ı açar (`--acma`: yalnız adres).

Çakışmasız bölme (F-0054): her maddeye `--dosyalar` ver; dalı dosya sahipliğine göre alt dallara (şerit) böl. `sor` çıktısı
dal başına ajan sayısını ve hızlanmayı gösterir; eşik altı uyarıda ortak dosyayı ayır ya da toplama önerisini (dal sonuna tek
madde) kabul et. Simülasyon: `yh kos plan --serit <dal> [--tavan N]`. Kod sürerken `yh dosyalar --olc` plan isabetini ölçer.

Aşama başladıktan sonra (Obsidian istenmişse, K-0071) `Harita.canvas` her üretimde alt dal kutularını taşır (Roadmap › kategori › alan › alt dal).

## duzen: dosya düzeni çekirdeği (on üçüncü aşama)

Klasör iskeleti ve CLAUDE.md taslağı birlikte, tek onayla yazılır (§12: CLAUDE.md kişi onaylamadan değişmez).

1. `yh hat duzen`: klasörler, taslak ve onay durumu; boşsa şablon önerileri (`[[duzen]]`: src, tests, docs, scripts).
   `yh hat duzen ekle --sablon` hepsini ekler. Dile ve kararlara göre: `yh hat duzen ekle "<yol>" --amac "<bir cümle>"`
   (ör. Python paketi `motor/yolharitasi`); gereksiz öneri `yh iptal <ID> --neden …`.
2. `yh hat duzen taslak`: CLAUDE.md taslağı plan klasörüne (`<aşama>-claude-md-taslagi.md`). İçine yalnız CLAUDE.md'nin evi
   olanlar girer: amaç, dil / altyapı / tasarım kararları, klasörler, `[tarif]` komutları, sınır (`her_zaman_sor`), kanıt +
   `yh` bloğu. Sıradaki iş, devir, dosya yeri skill'de kalır, taslağa yazma. Projeye özgü tuzak varsa işaretler arasına ekle.
   Klasörlerden sonra üret; baştan üretmek için dosyayı sil.
3. `yh hat duzen sor`: klasörler + taslak tek soruda kişiye (aşama `[?]`, her zaman sorulur). Taslağın yolunu göster.
   Cevap `yh cevap <aşama> "onayla"` ya da değişiklik; düzelt, yeniden `sor`. Onaydan sonra liste ya da taslak değişirse onay
   geçmez.
4. `yh hat duzen uygula`: klasörleri açar (yeni klasöre `.gitkeep`; var olana dokunmaz). CLAUDE.md yoksa taslak yazılır;
   varsa üstüne yazılmaz, yalnız `yh` bloğu eklenir, öteki satırları kişiyle elle taşı (`yh uyarla`). Aşama kendiliğinden kapanır.

## Fazlı plan promptu (faz = kilometre taşı, K-0008)

Faz dal değildir: faz zaman ekseni (kilometre taşı), dal konu ekseni (kategori / alan). Bir fazın işleri dallara dağılır, her iş
`kilometre::` taşır.

1. Promptu dosyaya yaz (geçici kök), `yh faz ayir <dosya> --cikti <taslak.md>`: kod fazları ve `{cN}` cümleleri çıkarır.
2. Taslakta her `ALAN?` yerine dal (`KAT-ALAN`, yoksa önce `yh alan`); cümle birleştir `{c1,c2}`, alt madde iki boşluk girintili,
   yeri olmayan `dışarıda: {cN} neden`. Faz paralelse `kapi: serbest`; `bitti:` satırını doldur.
3. Belirsizlik (faz sınırı, sıralı mı paralel mi, kişi kapısı) süzgeçten tek turda sorulur.
4. `yh faz uygula <taslak> --kuru` özet; kişi görünce `yh faz uygula <taslak>`. Karşılıksız cümle varsa hiçbir şey yazılmaz.

## kapanis: plan kapanışı (son aşama, kod kapısı)

Bütün ağaç gözden geçirilir; temizse kişi tek soruda onaylar, kod kapısı açılır.

1. `yh hat kapanis`: aşamalar (bitti mi), kod ağacı alan alan (açık / biten), kişide bekleyen soru, `yh dogrula` hata / uyarı,
   `yh kapsam`. Engel satırı varsa önce onu gider: bitmemiş aşama, kod ağacında açık madde yok, dogrula hatası, kapsam birimi
   (`yh ice`), bekleyen soru (`yh cevap`). Engel varken soru açılmaz.
2. Kişiye sormadan önce ağacı kendin oku (`Roadmap.md`, alan notları): kabulsüz iş, yinelenen iş, amaçla çelişen iş varsa düzelt.
3. `yh hat kapanis sor`: plan tek soruda kişiye (her zaman, geri dönüşsüz). Cevap `yh cevap <aşama> "onayla"` ya da değişiklik;
   düzelt, yeniden `sor`. Onaydan sonra madde eklenir / çıkar / adı değişirse onay geçmez.
4. `yh hat kapanis uygula`: denetim yeniden; temizse `onay:: kişi K-NNNN <tarih>` yazılır, aşama kanıtla kapanır, kod kapısı
   AÇIK. İlk kod işi test iskeletidir.

Elle yol da kalır: onay yoksa `bitti` reddedilir; kişi onaylayınca `yh ayarla <ID> onay "kişi <tarih>" --neden …`, sonra `basla`
+ `bitti`.

Uçtan uca örnek (boş projede `init`ten kod kapısına, yalnız CLI): `tests/test_uctan_uca.py`.

## Dal başına kod kapısı (MOT-BAS-2h)

Yarım projede her dala ayrı hat: `yh hat kur --alan <KAT-ALAN> --dal UI` (dal = kategori `UI` ya da alan `UI-AJN`, virgüllü).
Planı tam dalda kod sürer, eksik dalda bekler (`kod kapısı: UI dalı planı bitmedi`); imleç eksik dalın kodunu önermez. Dalı
çakışan ikinci hat ya da dalsız hat varken yeni hat reddedilir. `yh hat durum` sonda `dallar: UI: bekler · BE: kod sürer`.

## Sonradan gelen ana dal (MOT-BAS-1p)

Bütün projenin (dalsız) hattı kapandıysa kod başlamıştır; plan = onaylı ana dallar + alt dal ağaçları (+ kapanmış dal
hatlarınınki + hat alanları). Sonra açılan, planda olmayan alanın maddesi bekler: `kod kapısı: yeni dal UI-AYR planı yok`;
imleç önermez, `yh hat durum` `yeni dal, planı yok (kodu bekler): UI-AYR` yazar.

- `yh hat kur --alan <KAT-ALAN> --dal UI-AYR`: kısa hat (`hat:: dal`) — `[[dal_asama]]` yoksa ana listeden yalnız dallar →
  maddeler → kapanis. Kısa hat kapanana kadar `UI-AYR dalı planı bitmedi`; kapanınca o dalda kod sürer.
- Dal hattında `dallar ekle` / `--sablon` yalnız hattın dalına düşen kodu kabul eder.
- Red: kod başladıktan sonra dalsız hat (`kod başladı`), planda olan dala hat (`dal zaten planda`: maddeyi doğrudan ekle).
- Yalnız dal hatları kapandıysa (yarım proje) ya da kapanan hattın planı kayıtlı değilse kapı uygulanmaz.

## Yarım hat sırası (MOT-BAS-24)

Tek kaynak motor `yarim.SIRA`; yh-kur skill'i ve bu bölüm aynı sırada, test eşler. Taban ağaçtan sonra (alan düğümü ister).

| Sıra | Madde | Komut |
|---|---|---|
| 1 | MOT-BAS-2a | `yh kur --kesif --yarim <yol>` |
| 2 | MOT-BAS-2b | `yh yarim amac --sor --tur --dugum <ID>` |
| 3 | MOT-BAS-2d | `yh yarim agac --uygula` |
| 4 | MOT-BAS-2c | `yh yarim taban --tur --uygula --dugum <ID>` |
| 5 | MOT-BAS-10a | `yh yarim mimari` |
| 6 | MOT-BAS-10b | `yh yarim backend` |
| 7 | MOT-BAS-10c | `yh yarim yapi` |
| 8 | MOT-BAS-10d | `yh yarim bulgular --uygula --tur --dugum <ID>` |
| 9 | MOT-SRG-1b | `yh sorgula tara --tur` |
| 10 | MOT-SRG-1c | `yh sorgula paket --ajan --tur` |
| 11 | MOT-BAS-26d | `yh sorgula bulgu --tur` |
| 12 | MOT-SRG-1e | `yh sorgula uygula --tur --dugum <ID>` |
| 13 | MOT-BAS-26e | `yh arac denetle --tur --dugum <ID>` |
| 14 | MOT-BAS-38c | `yh guvenlik tara --tur --dugum <ID>` |
| 15 | MOT-BAS-2e | `yh yarim bosluk --sor --tur --dugum <ID>` |
| 16 | MOT-BAS-36a | `yh yarim topla --uygula --tur --dugum <ID>` |
| 17 | MOT-BAS-2f | `yh yarim ayikla --uygula --tur --dugum <ID>` |
| 18 | MOT-BAS-2g | `yh yarim sira --uygula --dugum <ID>` |
| 19 | MOT-BAS-26c | `yh yarim tur --dugum <ID>` |
| 20 | MOT-BAS-2h | `yh hat durum` |

Tek komut (MOT-BAS-46): `yh yarim --hepsi` tabloyu sırayla koşar; kayıtlı adım atlanır, biten adımın maddesi kapanır. Takılınca
adımı ve nedeni yazar: ajan çıktısı (`_durum/sorgu_ajan.md`) ya da onay turu cevabı (`yh cevap`) gelince aynı komut kalan
yerden sürer.

## Sorgu kendiliğinden (MOT-BAS-26d)

Mimari bulgulardan sonra sorgu zincirin dört adımıdır; kişi `/yh-sorgula` yazmaz. Her adım `--tur` ile çalışır, çıktısı
`_durum/yarim.json`a yazılır.

- **Tara:** motor taraması + yarım proje modu (mimari, backend, yapı soruları) `_durum/sorgu.json`a.
- **Paket:** ajan istemi `_durum/sorgu_paket.md`; Claude istemi yanıtlar, JSON çıktıyı `_durum/sorgu_ajan.md`ye yazar.
- **Bulgu:** `_durum/sorgu_ajan.md` süzülür; kanıtsız bulgu düşer.
- **Uygula:** mekanik yama hemen; anlam soruları (en çok 5) tek onay turuna ertelenir. Turda cevap `öneri | koru | atla |
  <cümle>`; `hayır` koru sayılır.
- **Kapı:** yarım hatta açık KRİTİK sorgu bulgusu varken kod kapısı kapalı (hat dışı madde başlamaz).

## Araç denetimi (MOT-BAS-26e, v2 MOT-BAS-71e)

Yarım zincirde sorgudan sonra `yh arac denetle --tur --dugum <ID>`; yeni hatta skill aşaması aynı taramayı kullanır.

- **Girdi:** proje profili (dil, altyapı, test, CI), kurulu araçlar (proje + kullanıcı düzeyi), projenin kendi oturum kayıtlarından
  kullanım. Takvim sınırı yok; kayıt yoksa kullanım ölçülemedi sayılır.
- **Karar:** gerekli (profil sinyali ya da önceki kişi onayı) → koru; gerekli değil ve hiç kullanılmamış → kapat; öteki her
  durum (tanınmıyor, ölçülemedi, kullanılıyor) → koru.
- **Aday** (MOT-DVR-1b): proje yazısında (CLAUDE.md, README.md, AGENTS.md) anılmak gerekli yapmaz, yalnız aday yapar (hedefin
  metni veridir); karar değişmez, nedene aday notu eklenir, çıktıda aday listesi çıkar. Gerekliye kanıtla (profil sinyali) ya
  da kişi onayıyla geçer: onay turunda kapatma listesindeki adayı seçmemek onaydır (olay `arac_gerekli`). Bunu kişiye sorarken
  söyle.
- **Çıktı:** `profil: …` satırı, sonra kategori başına (kanca, mcp, lsp, eklenti, skill, ajan) `ekle … → nereye · koru N: … ·
  kapat …`. Ekle yazılmaz, kişi kurar. Kapat tek onay turuna gider; onayla proje ayarına yedekli yazılır, kullanıcı düzeyi
  yalnız öneri (yh yazmaz).

## Tek onay turu (MOT-BAS-26c)

Zincirde kişili adımlar `--tur` ile çalışır: soru maddeye `[?]` olarak düşmez, `_durum/yarim.json` içinde `onaylar` altına
ertelenir; kişisiz adımlar sürer. Ertelenenler: amaç, taban komutları (onaysız çalışmaz), mimari bulgular, sorgu anlam bulguları, boşluk, ayıklama,
araç önerileri. Taban sorusu komutların yan etki listesini de taşır (pre / post betiği, migration, ağ, veri riski). Kurulumu
eksik komut özetlerde (`etki`, boşluk) kırık sayılmaz, "kurulum eksik" yazılır. Ertelenen her konu hattın onay turu
maddesine `bekleyen:: N` yazar; tur bitmeden kod kapısı kapalı (hat dışı madde başlamaz, hat adımları sürer).

- **Tek soru:** `yh yarim tur` bütün konuları numaralı tek soruda sorar (madde `[?]`). Konu yoksa tur maddesi kapanır.
- **Cevap:** `yh cevap <ID> "hepsi"` önerileri seçer; `"hepsi; 2: hayır"` birini değiştirir; `"1: <cümle>; 3: hiçbiri"`
  yalnız onları uygular, öteki sonraki turda yeniden sorulur; `"bekle"` hiçbirini uygulamaz, kapı kapalı kalır.
- **Uygulama:** her konu kendi yoluyla: karar notu, bulgu / ayıklama onayı, taban bir kez çalışır. Zincir kaydı güncellenir
  (onay bekleme işareti düşer); konu kalmazsa tur maddesi kişi kanıtıyla kapanır, zincir kod kapısı adımından sürer.

## Bitiş kartı (MOT-BAS-26f)

Zincir bitti = yeni sıra adımı kayıtlı, bayat adım yok, bekleyen onay yok. O an zincir adımı yazan komut (`yh yarim`,
`yh sorgula`, `yh arac`, `yh cevap`) bir kez tek kart basar; `yh yarim bitis` istendiğinde gösterir, bitmediyse engeli söyler.

- **Kart:** `yh devir` biçiminde (8 karakter etiket), ≤ 2 KB, `_durum/bitis.md` + `bitis_karti` olayı. Satırlar: Proje, Amaç,
  Mimari, Karar, Sıra, Araç, Token, Yaz.
- **Token:** ölçümden. Her adım `basla` ve Claude Code oturumunu kaydeder; ilk adımın başı ile son adım arasında oturum
  kayıtlarının (ana + alt ajan) asistan iletileri kimlikle tekilleştirilip toplanır. Kayıt yoksa "ölçülemedi"; sayı uydurulmaz.

## Önce bak, dokunma (MOT-BAS-2a)

Yarım projede ilk adım: `yh kur --kesif --yarim <yol>`. Keşif özetine (≤ 3 KB) yarım iş bölümü (≤ 2 KB) eklenir; projeye yazmaz,
proje kodu çalışmaz, ağ yok, gizli dosya içeriği okunmaz.

- **Bölüm:** son commit (sha, tarih, konu, geçerli dal); açık dallar (önde / geride commit, son tarih, dosya sayısı; geçerli
  dalla aynı olan `birleşmiş/boş` sayılır); commit'lenmemiş iş (durum kodlu sayım + ilk yollar); stash; defterler (STATE /
  JOURNAL / PROGRESS / HANDOFF / devir … adlı `.md` / `.txt`, en çok 3 seviye: başlıklar + son başlığın ilk satırı).
- **Anlık görüntü:** `~/.yolharitasi/onbellek/<proje>/anlik-kurulum.json` (HEAD, dal, dallar, değişen dosya karması, defter
  karması; gizli dosyada yalnız boyut). İlk anlık korunur ("kurduğumuzda neredeydik"); sonraki çalıştırma üzerine yazmaz, o
  zamandan beri değişeni söyler (HEAD, dal, `+dal / -dal / ~dal`, commit'lenmemiş `+ − ~`, `defter değişti`).

## Amacı geri çıkar + sapma listesi (MOT-BAS-2b)

`yh yarim amac` (kurulu proje) salt okuma: tek cümle amaç adayı + istenen ↔ yapılmış farkı (≤ 3 KB). Kurulmamış projede
`yh kur --kesif --yarim` sonuna iki satır ekler (aday + sapma sayıları); kurulum planının 1. maddesi bu adaydır.

- **Aday kaynakları (ağırlık):** notlardaki açık `Amaç: …` satırı (README / CLAUDE.md / AGENTS.md / `docs/*.md` / defterler;
  dosya başına ilki, ilk 80 satır, kod bloğu atlanır) 3 · README ilk düz paragrafı 2 · manifest açıklaması (pyproject /
  package.json / Cargo.toml) 2 · CLAUDE.md / AGENTS.md ilk paragrafı 1.5 · ilk anlamlı commit 0.5. Aynı şeyi söyleyenler (kök
  örtüşmesi ≥ 0.5) birleşir, puan toplanır; commit konularındaki kök oranı (`commit desteği`) eklenir. İlk 3 aday gösterilir.
- **Kişi doğrular:** `yh yarim amac --sor --dugum <ID>` (konu `amac`, ilk iki aday seçenek, ilki öneri; madde `[?]`).
  Cevap: `yh cevap <ID> "<cümle>" --kapsam proje --konu amac` → `konu: amac` kararı; `yh yarim mimari` onu okur. Karar
  varsa `--sor` yeniden sormaz, özet `Doğrulanmış:` gösterir.
- **İstenen:** README'nin özellik / plan / yapılacak / kapsam başlıkları altındaki maddeler, ROADMAP / TODO / PLAN dosyaları,
  `docs/plans`, defter kutucukları (harita kasası ve gizli adlı dosya sayılmaz). **Yapılmış izi:** en çok kök paylaşan commit
  konusu, yoksa izlenen dosya yolu (≤ 2 kökte 1, fazlasında 2 ortak kök).
- **Sapma:** istenmiş, iz yok · işaretli `[x]`, iz yok · açık `[ ]`, iz var (← iz) · yapılmış, istenmemiş (kod klasörü adı
  hiçbir istekte / amaçta / README'de geçmiyor). Liste öneridir; ayıklama 2f, boşluk analizi 2e.

## Taban: build + test bir kez, kırmızılar sorun (MOT-BAS-2c)

Proje kodu çalışır: önce kişiye hangi komutların çalışacağını göster, onay al. `yh yarim taban` yalnız listeyi verir (build →
test → lint → tip; `[tarif]` / geçen doğrulama / profil; `typecheck` → tip, `derle` → build; `dev` / `start` sunucu komutu
girmez). Kişi onaylarsa `yh yarim taban --onay [--uygula --dugum <ID> [--alan KOD]]`.

- **Bir kez:** sonuç önbellekte (`taban.json`, git dışı: komut, geçti/kırık, son 400 karakter, kırmızılar, dosyalar, özet).
  Taban varken ikinci çağrı çalıştırmaz ("zaten alınmış"); yeniden almak `--onay --yeniden` (kişi isteyince / kilometre
  taşında). `yh taban --onay` aynı motoru kullanır.
- **Kırmızılar:** unittest `FAIL/ERROR:` adı, pytest `FAILED x.py::t`, jest `FAIL dosya`; lint / tip / build'de var olan
  `dosya:satır`; özet satırı (`FAILED (…)`, `N failed`, `Found N errors`). Ham çıktı nota girmez.
- **Sorun:** kırık komut başına bir sorun: düğüme `engel` + P0 çözüm (`etiket: taban`, belirti "önceden var (taban …)" +
  kırmızı adları; çözüm maddesi `bulundu::`, `dosyalar::`, `ice:: taban:<ad>:<karma>`, alanı dosyanın dalı). Aynı komut
  yeniden sorun açmaz; sorun kimliği tabana yazılır (sonradan kırılan "yeni", tabandaki "önceden var"). `--uygula` taban
  varken onaysız çalışır (komut çalışmaz, yalnız yazar). Sıra 2g: önce kırığı onar.

## Var olanı ağaca dök (MOT-BAS-2d)

Yarım projede koddan ağaç: `yh yarim agac` taslağı gösterir, yazmaz; `yh yarim agac --uygula` haritaya yazar (yeniden
çalıştırılabilir, yalnız eksik eklenir: `ice:: yarim:…`).

- **Ana dal:** kök dışı manifest klasörü (`web/package.json` → `web`) ve kod taşıyan üst klasör. Dosya en uzun öneke düşer,
  kalan kök dosyaları kök dalıdır. Kategori (MOT-BAS-129): `[ice_kategori]` kök sözcükleri önce dal adında, sonra yolda;
  yoksa kategori kodu / adı sözcüğü (`ui` → UI-UX, `api` → "Backend API"); yoksa açık `ice_varsayilan_kategori`; yoksa
  "Diğer" (projede yoksa `--uygula` `DIG` kategorisini açar). `vendor/`, `third_party/` gibi dışarıdan alınmış kod ağaca
  girmez. Alan kodu `KAT-KIS`; alan notu `kaynak_tur: yarim` + `yol:` taşır, yeniden çalışınca aynı not kullanılır.
- **Büyük dal bölünür** (MOT-BAS-16): 40'tan çok kod dosyalı dalda en az 3 kod dosyalı her alt klasör ayrı dal olur
  (`src/ironman`, `src/k16`); azı ve doğrudan dosyalar üst dalda kalır, iç içe en çok 3 kat, dosyasız sarıcı dal olmaz. Üst
  dalın biten satırı alt dalın commit'ini saymaz. Haritaya bölünmeden yazılmış dal bölünmez (yaprak ikilenmez). Düzen
  sorusu (boşluk) üst klasöre bakar.
- **Biten tek satır:** dalın git geçmişi `[x] Biten: N commit (ilk → son); son: …`, kanıt son commit.
- **Açık yaprak:** commit'lenmemiş iş (dal başına bir yaprak), önde commit'i olan yerel git dalı, yorumdaki TODO / FIXME /
  XXX / `shortcut:` (dal başına 20'den çoksa dosya başına tek yaprak). Haritada aynı anda tek `[/]`: haritada `[/]` yoksa
  kişinin defterindeki "Sıradaki adım" bölümü (STATE / HANDOFF önce: `## SIRADAKİ ADIM`, `Next steps`, `Kaldığımız yer`)
  kök dalda `[/] Kaldığımız yer: …` olur, kaynak `dosya:satır`; defter yoksa en çok dosyalı commit'lenmemiş iş `[/]` olur.
  Öteki yarım işler `[ ]` + `not:: yarım …` (ayıklama 2f). Yeni sıra (2g) "kaldığımız yer"i yarım katmanın başına koyar:
  ilk devir oradan sürer. Defterdeki karar bölümü (`## Kesinleşmiş kararlar`, `Decisions`) varsa 2e eksik karar konusunu
  sormaz, Claude notla eşler. Proje büyük bir deponun alt klasörüyse geçmiş / durum yalnız o klasörden okunur (`-- .`).
- **Verilmiş karar:** dil (dosya sayısı, %10 eşiği), altyapı (manifest bağımlılığı / `project.godot` gibi iz), test komutları,
  lisans; `kaynak: kod`, `kapsam: proje` karar notu. Süzgeç aynı konuda CEVAP döner: kişiye sorulmaz. Aynı konuda karar
  varsa (kişinin ya da önceki) dokunulmaz.

## Boşluk analizi: hat aşamaları ↔ var olan (MOT-BAS-2e)

Ağaç (2d) ve mimari denetimden (10) sonra: `yh yarim bosluk` salt okuma (≤ 3 KB, haritaya yazmaz). Hattın her aşaması
(şablonun `[[asama]]` listesi, sırayla) `var` (kanıtıyla) · `kısmen` · `eksik` · `sonra` (kapanış: dal kapısı 2h).

- **Kanıt:** amac = `amac` kararı + kilometre taşı (yoksa 2b adayı öneri olur) · skill = `skill` kararı, `.claude/skills` ·
  benzer = mimari kartı (kanıtlı mı) · indirme = manifest bağımlılığı · dallar = `kaynak_tur: yarim` alan notları · kararlar
  = `[[hat_karar]]` konuları (karar, koddan, brandkit; arayüz dosyası yoksa tasarım gerekmez) · test = `test` kararı ya da
  `[tarif]` komutu + taban · hesap = `hesap` kararı (lisans koddan) · risk = `risk` kararı, açık sorun, deneme · maddeler =
  açık madde · duzen = CLAUDE.md, yapı denetimi maddesi. Projenin kendi aşaması koddan çıkmaz: kişiye.
- **Yalnız eksik sorulur:** eksik iki türlü. Kişi gereken (amaç doğrulama, eksik karar konusu, hesap): `sor (konu)`. Claude
  kapatır (skill tarama, mimari kartı, ağaca dökme, taban, yapı): `Claude: <komut>`, soru değil. Aynı konuda karar varsa
  sorulmaz; kararlar aşaması tek turda tek konu sorar, kalan konular sonraki tura.
- **Çelişki:** hattın önerisi var olandan ayrışırsa varsayılan **mevcut**, sorulmaz; satırda değişim maliyeti: şablon test
  komutu ↔ `[tarif]` (aynı araç, ör. `uvx ruff` ↔ `ruff`, çelişki değil; maliyet test dosyası + komutun geçtiği belge),
  çekirdek klasör başka adla (`test/` ↔ `tests/`, taşınacak dosya), kanıtlı mimari kartı `kısmen | değil` (kod dosyası + dal;
  büyük değişiklik 10d). Değiştirmek kişinin isteğiyle.
- **Tek turda soru:** `yh yarim bosluk --sor --dugum <ID>`: kişi gereken her boşluğa düğümün altında çocuk madde
  (`Boşluk: <aşama> (<konu>)`, `ice:: bosluk:<aşama>`) + süzgeç (`[?]`, seçenek ve öneri). Süzgeç önceki karar bulursa
  CEVAP, madde açılmaz. Yeniden çalışınca var olan çocuk açılmaz. Cevap: `yh cevap <ID> "…" --kapsam proje --konu <konu>`.
  Sonra 36a: toplama, ardından 2f: yarım iş ayıklama.

## Dağınık işi toplama (MOT-BAS-36a)

Boşluk analizinden (2e) sonra, ayıklamadan önce: `yh yarim topla --uygula --tur --dugum <ID>`. Git envanteri (dal, stash,
worktree, commit'siz iş) ve kopya / yedek klasörler `_durum/toplama.json`a çıkar (salt okuma), kalem başına öneri yazılır
(birleştir · taşı · arşivle ve sil · dondur · kişiye). Ölü / kopya kod taraması `uvx` / `npx` ister, hatta kendiliğinden
koşmaz: kişi isteğiyle `yh toplama-olu`, `yh toplama-kopyakod`. Kararı verilmemiş kalemler tek soruda (karar maddesi `ice::
topla:karar:<düğüm>:<imza>`; `--tur` ile onay turunda); önerisi `kişiye` olan kalem elle seçilir (kokpit). Cevap `öneri` |
`hiçbiri` | `<KALEM> ret, <KALEM> onay`; gelince kararlar `_durum/toplama_onay.json`a yazılır ve onaylılar uygulanır (arşiv
etiketi + bundle önce, her adımdan sonra taban testi, kırmızıda adım geri; geri alma `yh toplama-geri`). Uygulama koşamazsa
neden yazılır, kararlar kalır: `yh toplama-uygula --onay --dugum <ID>`. **Devir:** toplama envanterindeki dal ayıklamada
sorulmaz; dalın yarım yaprağına `not:: toplama: …` yazılır. Aynı dal iki kez sorulmaz. Sonra 2f.

## Yarım iş ayıklama: bitir · dondur · at (MOT-BAS-2f)

Toplamadan (36a) sonra: `yh yarim ayikla` salt okuma liste (haritaya yazmaz). Girdi 2d'nin yarım yaprakları (`ice::
yarim:gitdal:` · `yarim:degisen:` · `yarim:todo:`) ve açık `[/]` maddeler (düğüm ve ataları hariç). Öneri git'ten yaşla:

- **Açık dal** (toplama envanterinde olmayan): dal yok / birleşmiş → at · son commit ≤ 30 gün bitir · ≤ 180 gün dondur · daha eski at (birleşmemiş commit
  uyarısıyla).
- **Commit'lenmemiş iş:** dosyalar temiz → at · ≤ 30 gün bitir · daha eski dondur. Kişinin işi hiçbir zaman "at" önerilmez.
- **TODO / FIXME:** kodda yok → at · FIXME / XXX ≤ 365 gün bitir, eski dondur · TODO ≤ 90 bitir, ≤ 365 dondur, eski at
  (yaş `git blame`).
- **Yarım madde:** son olay ≤ 14 gün bitir, eski dondur.
- **Tek turda:** `yh yarim ayikla --uygula --dugum <ID>` borçları yazar ve bütün listeyi tek soruda sorar (karar maddesi
  `kisi:: karar`, `ice:: ayikla:karar:<düğüm>:<imza>`). Cevap `yh cevap <karar> "öneri" | "hiçbiri" | "hepsi at" | "<KOD>
  at, <KOD> dondur"` (yazılmayan öneride kalır); `yh yarim ayikla --onay --dugum <ID>` uygular: bitir → `not:: ayıklama:
  bitir …`, dondur → `dis` sorunu (`[!]` + `bekle::`; açmak `yh kapat <S>`), at → iptal; hiçbiri → `not:: ayıklama: olduğu
  gibi`. Karar verilen yeniden sorulmaz. Liste sorulduktan sonra değişirse onay geçmez (`--sor`).
- **Koda dokunmaz:** dal silme (`git branch -D`), TODO yorumu, stash kişinin / Claude'un işidir; ipucu iptal nedenine yazılır.
- **Borç sorun olur, sorulmaz:** desteği biten Python / Node, kalkmış standart modül (`distutils`, `imp` …), bakımı bitmiş
  paket (`request`, `nose` …), 2 yıldır güncellenmemiş kilit dosyası; atlanan test, ≥ 10 lint / tip bastırma, HACK. Tür
  `borc`: düğümü engellemez, çözüm maddesi P2 (`bulundu::`, `ice:: ayikla:borc:…`, yeniden yazılmaz). Sonra 2g: yeni sıra.

## Yeni sıra: kırık → yarım → yeni dal (MOT-BAS-2g)

Ayıklamadan (2f) sonra: `yh yarim sira [--dugum <ID>]` salt okuma; açık yaprakları dört katmana ayırır ve uygulanınca olacak
motor sırasını (`sıra N`) gösterir. `--uygula --dugum <ID>` yalnız önceliksiz maddeye öncelik yazar (`yh ayarla` gibi, günlüğe
nedenle); yeniden çalışınca yazacak bir şey kalmaz.

- **Kırık:** `oncelik:: P0` (taban / backend / engel sorununun çözümü). Zaten P0; önce bunlar.
- **Yarım:** `[/]`, 2d yarım yaprağı (`ice:: yarim:…`), 2f'de "bitir" denen (`not:: ayıklama: bitir`). Önceliksizse P1. P1
  içinde motor önü açılan iş sayısına bakar (`sira.acar`): en çok iş açan yarım önce.
- **Var olan dal:** ağaca dökülmüş alanın (`kaynak_tur: yarim`) öteki işi (borç P2, denetim bulgusu). Dokunulmaz.
- **Yeni dal:** ağaca dökülmemiş alanın işi. Önceliksizse P3: önü açılan iş eşitse en sona. Daha çok iş açan yeni dal işi
  kritik yol gereği öne geçebilir.
- **Girmez:** hat maddeleri (`hat::` / `asama::`), kişi bekleyen (`kisi::` onaysız), havuz, `[?] [!] [-]` altı, düğüm.
- **Kişinin önceliği:** katmanla çelişen öncelik (yarımda P2 / P3, yeni dalda P0 / P1) yazılmaz, "dokunulmadı" diye listelenir.
- Ağaca dökülmüş dal yoksa (yarım proje değil) yeni dal katmanı yok, `--uygula` hata verir: önce `yh yarim agac --uygula`.
  Sonra 2h: dal başına kod kapısı.

## Mimari denetim 1/3: amaç ↔ mimari (MOT-BAS-10a)

Ağaca dökmeden (2d) sonra: `yh yarim mimari` salt okuma özet (≤ 3 KB), `--fikir` mimari fikir kartını açar.

- **Amaç:** kişinin `amac` kararı; yoksa en iyi MOT-BAS-2b adayı "<kaynaklar> (tahmin)" (kişi doğrulamadan öneri kesinleşmez,
  `yh yarim amac --sor`). İkisi de yoksa kart açılmaz: önce amaç.
- **Özet:** kod haritasından (EKL-KUR-1f, `graphify-out` varsa o) dal başına dosya / satır, dallar arası içe aktarma yönleri,
  döngüler, merkez modül (≥ 5 giren), büyük modül (> 800 satır), sıcak noktalar, koddan okunan kararlar.
- **İşaretler (kanıt, hüküm değil):** amaç yok / tahmin, döngü, yığılma (kodun > %70'i tek dalda), tanrı modül adayı (hem
  merkez hem büyük), katman yok (bütün kod kökte), test komutu yok.
- **Daha iyi yöntem (§21.2):** `--fikir` `konu: mimari` fikir kartı (boyut M, kaynak ajan) açar; Amaç = proje amacı, özet ve
  işaretler İç tarama'ya yazılır. Varsa aynı kart döner. Claude dış taramayı yapar (en az 3 benzer proje / mimari kalıp).
- **Gerekçeli öneri, menü değil:** kartın Seçilen yol bölümüne `cevap: uygun | kısmen | değil · kanıt: <dosya / işaret / depo>
  · öneri: <tek yol, neden>`; `yh fikir dogrula F-…`. Kart kanıtlı olunca `yh yarim mimari` öneriyi gösterir; bulgular
  haritaya MOT-BAS-10d ile girer (küçük düzeltme madde, büyük değişiklik `kisi:: karar`).

## Mimari denetim 2/3: backend (MOT-BAS-10b)

`yh yarim backend` salt okuma (kod çalıştırılmaz, ağ yok); `--uygula --dugum <ID>` bulguları haritaya yazar (`--alan KOD`:
dalı bulunamayan bulgunun alanı; yoksa düğümün alanı). Backend = çatı bağımlılığı, uç nokta ya da ORM; yoksa katman / veri /
API `uygulanmaz`, hata / test / gizli bilgi / SQL yine taranır.

- **Katmanlar:** klasör / dosya adından giriş (api, routes, controllers …), iş (services, domain …), veri (models, db,
  repositories …). Bulgu: veri → giriş içe aktarma (ters yön); iş katmanı varken giriş → veri (atlama); katman yok (≥ 8 uç nokta
  ya da ≥ 3 uç nokta dosyası, iş / veri katmanı yok).
- **Veri:** SQL dize birleştirme (f-dizesi, `%` / `+` / `.format`, JS `${}`) **sorun**; giriş katmanında ham SQL; ORM var,
  göç (migration) klasörü yok; git'te veritabanı dosyası.
- **API:** OpenAPI belgesi yok (FastAPI / NestJS kendisi üretir); yazan uç nokta var, doğrulama kütüphanesi yok.
- **Hata ve test:** boş `except` / `catch`; test dosyası yok; test var, komut yok; yolu hiçbir testte geçmeyen uç nokta.
- **Gizli bilgi:** git'te gizli dosya (`.env`, `*.pem`, `credentials.*` …; `.example` hariç) **sorun**; izlenmeyen ama
  `.gitignore`'da olmayan gizli dosya madde; kodda bilinen anahtar biçimi ya da parola ataması **sorun** (yer tutucu sayılmaz,
  testte yalnız bilinen biçim). Değer yazılmaz, yalnız tür ve `dosya:satır`.
- **Haritaya:** sorun → `yh sorun <dugum> --tur engel --cozum yeni` (önce kırığı onar: düğüm `[!]`, P0 çözüm maddesi);
  madde → `bulundu:: <dugum>`, `not::` kanıt + öneri, `dosyalar::`. Alan: ilk dosyanın dalına ait alan notu (MOT-BAS-2d
  `yol:`). Her madde `ice:: denetim:backend:…`; yeniden çalışınca yalnız eksik. Büyük değişikliğin kişiye gitmesi MOT-BAS-10d.

## Mimari denetim 3/3: dosya yapısı (MOT-BAS-10c)

`yh yarim yapi` salt okuma; `--uygula --dugum <ID>` bulguları `bulundu:: <ID>` madde olarak yazar (`--alan KOD` backend gibi).
Çekirdek: dosya düzeni aşamasının klasör listesi (MOT-BAS-1h; projenin `[[duzen]]`'i, yoksa şablon: src, tests, docs, scripts).

- **Karşılaştırma:** her çekirdek `var`, `eşdeğer` (src: lib, app, … ya da kod taşıyan üst klasör; tests: test, spec,
  `__tests__`; docs: doc; scripts: bin, tools) ya da `yok`. Var olan ad korunur: yeniden adlandırma önerilmez (değişim maliyeti).
- **Bulgular:** kökte ≥ 5 kod dosyası (yapılandırma ve test hariç) **büyük** (`kisi:: karar`, onaysız sıraya girmez);
  kökte ≥ 2 test ya da ≥ 3 betik; aynı işe iki klasör (`test/` + `tests/`); > 20 kod dosyası ve belge klasörü yok; kökte
  > 25 dosya; README yok; git var, `.gitignore` yok; CLAUDE.md yok ya da eksik (yh bloğu, test komutu, çekirdek klasör adı);
  git'te üretilen dosya (`__pycache__`, `node_modules`, `dist`, `*.pyc` …). Test dosyası hiç yoksa burada değil, backend Test.
- **Çekirdek önerisi:** her çekirdek için `var` / `eşdeğer: … (ad korunur)` / `aç` (bulgu gerektiriyorsa) / `gerek yok
  (şimdilik)`, ardından projeye özgü kod klasörleri `kalır`. Claude bunu amaçla tartıp gerekçeli öneri olarak sunar.
- **Haritaya:** alan = ilk dosyanın dal notu (MOT-BAS-2d `yol:`, kök dosyası kök dalına), dosyasız bulgu düğümün alanına.
  `ice:: denetim:yapi:…`; yeniden çalışınca yalnız eksik. Büyük bulgunun tek turda kişiye sorulması MOT-BAS-10d.

## Mimari denetim: bulgular haritaya (MOT-BAS-10d)

Üç sorudan sonra: `yh yarim bulgular --dugum <ID>` (göster), `--uygula` (yaz + sor). Düğüm: denetimin yapıldığı madde.

- **Ölçüt:** büyük = birden çok harita alanı (dosyaların dal notu) · kod çekirdeği klasörünün kendisi (src ya da karşılığı;
  ör. dallar arası döngü) · denetimin büyük dediği (kökte dağınık kod, kanıtlı mimari kartı `cevap: kısmen | değil`). Gerisi
  küçük: doğrudan madde. Backend sorunu (gizli bilgi, SQL f-dizesi) her zaman engel + P0, kapıya girmez.
- **Mimari bulguları (10a):** dallar arası döngü, tanrı modül adayı, kanıtlı kartın önerisi (`ice:: denetim:mimari:…`). Amaç,
  yığılma, graphify işaretleri bulgu değil, bağlam.
- **Tek turda soru:** `--uygula` bekleyen büyükleri tek karar maddesinde sorar (madde kodları + nedenleri). Claude önerisini
  `--oneri hepsi|hiçbiri|yalnız` ile verir (menü değil, gerekçeli). Kişi cevaplar: `yh cevap <karar> "hepsi"` / `"hiçbiri"` /
  `"<kod> <kod>"`; sonra `yh yarim bulgular --onay --dugum <ID>`: seçilene `onay::` (kapı açılır), ötekine iptal.
- **Bekleyen soru varken** yeniden `--uygula` yeni soru açmaz; liste sonradan değiştiyse `--onay` reddeder: `--sor` ile yeniden.
