# Plan yürütücü (`yh kos`, `/yh-kos`, F-0003)

Motor ne yapılacağını söyler (`yh kos sonraki`) ve sonucu doğrular (`yh kos kaydet`). Kişi gerekene kadar durmaz (K-0014).
Token tasarrufu (K-0024): madde bu sohbetin modeliyle yapılabiliyorsa sohbette yapılır, alt ajan açılmaz; model değişecekse alt
ajan o modelle açılır. Bağlam eşiğinde zincir durmaz, gece sürücüsüne devredilir (her madde yeni oturum).

## Giriş: deney sonucu (MOT-KOS-1a, 2026-11-26)

| deney | sonuç |
|---|---|
| Agent `model: haiku`, `effort: low` | alt ajan `claude-haiku-5-5` bildirdi: model uygulanıyor |
| Agent `model: sonnet`, `effort: medium` | alt ajan `claude-sonnet-5-5` bildirdi: model uygulanıyor |
| efor alt ajanda görünüyor mu | ikisi de "istemde efor yazmıyor": içeriden doğrulanamaz; parametre kabul edildi, etkisi ölçülemedi |
| alt ajan iç içe ajan çağırıyor mu | Agent aracı var. context-mode kancası çağrı girdisini değiştirdiği için auto mod ilk çağrıyı onaylamıyor; aynı girdiyle ikinci çağrı geçti (sonnet), haiku yeniden denemedi |

Sonuç: zincir tek düzey kurulur. Orkestratör alt ajanı başlatır; alt ajan başka ajan başlatmaz (kanca + auto mod engeli,
ayrıca bağlam ölçümü bozulur). Model paketten kesin uygulanır; efor "en iyi çaba" sayılır.

## Döngü (orkestratör)

1. `yh kos sonraki --oturum <bu sohbetin modeli>` → `DUR <neden>` ise dur (aşağıda); `DEVRET …` ise `yh kos devret` (sürücüden önce açık sorunlar ve eksik dersler kendiliğinden maddeye
   döner, ardından `sira duzenle`; çıktıda `hazırlık: …` satırı), çıktıyı
   tek satırla ver ve dur (sürücü ayrı süreçte, sohbet kapansa da sürer; izleme `yh kos durum`). Değilse paket: ID, model,
   efor, `yürüt:` satırı, görev, dosyalar, doğrulama, dersler.
2. `yürüt: bu sohbet` → maddeyi bu sohbette yap; aşağıdaki sözleşme aynen geçerli (yalnız maddenin dosyaları, kanıtla
   `yh bitti`), sonucu tek satır yaz (`<KOD> bitti: <ne yapıldı, ne kazandırdı>`, sözleşmedeki açıklama kuralı;
   kişi her biten madde için bunu görür) ve 3'e geç; `kaydet --ozet` aynı açıklamayı `durum: bitti · …` biçiminde alır.
   `yürüt: bu sohbet (korunan yol: …)`: madde korunan yola (`.claude/`, `CLAUDE.md`) dokunuyor; işçiye verme, ana
   oturum yazar (MOT-BAS-120). `.claude/skills` yazımında kişiye kopyalama komutu verilmez; reddedilirse dolanma,
   `yh sor` ile izin iste (EKO-KSF-10). Öteki korunan yolda yazım reddedilir de dosyayı kişi kopyalarsa komut
   PowerShell biçiminde verilir (`mkdir -p`, `&&`, `/c/` yolu yok): `elle_komut.kopyala_komutu(kaynak, hedef)`;
   kişi "yaptım" deyince `elle_komut.dosya_geldi_mi` ile denetle (MOT-BAS-121).
   `yürüt: alt ajan` → Agent: `model` = paketteki model, `effort` = paketteki
   efor (kişi `/yh-kos` yazdı: açık istek), `subagent_type` `yh-isci`, istem = `[ctx:atla]` + paketin tamamı, başka bir şey
   değil. Sözleşme `.claude/agents/yh-isci.md` sistem isteminde (MOT-KOS-4), istemde tekrarlanmaz; yh-isci'de Agent aracı
   yok. Tip yüklü değilse (oturum açıldıktan sonra yazıldı) general-purpose + paket + aşağıdaki sözleşme. Ön planda bekle.
   `[ctx:atla]`: context-mode kancası Agent istemini değiştirince auto mod onayı düşer (kişi yokken zincir durur); yerel
   eklenti yaması bu işaretle istemi olduğu gibi bırakır (MOT-KOS-8).
3. Alt ajanın tek satırlık sonucu → `yh kos kaydet <ID> --ozet "<sonuç>"` (özet ≤ 160 karakter). `TAMAM` → 1. `TEKRAR` → aynı madde bir kez daha
   (efor +1). Satırın sonu `devam: aynı ajan` (model değişmedi) ise yeni ajan açma: aynı alt ajana SendMessage ile
   "kapanmadı: <neden>; devam et" yaz (dosyaları yeniden okumaz); `devam: yeni ajan` (model değişti) ise yeni Agent. `TEŞHİS` → 1
   (sonraki paket teşhis turu; bkz. Teşhis turu). `DUR` → dur.
   GRUP (MOT-KOS-7/29): `yh kos sonraki --grupla N` bağımsız eş maddeleri toplayabilir; çıktı `GRUP n paket: …` başlığı +
   `---` ile ayrılmış PAKET'ler olur. Hepsi tek alt ajana (aynı model/efor) gider; eşler `[ ]` kalır, her madde ayrı
   `yh bitti <ID>` ile kapanır, orkestratör her ID için ayrı `yh kos kaydet <ID>` verir. Bayraksız = tek paket (`--grupla 1`).
4. Ana sohbete yalnız paket + 1 satır girer; dosya okuma, test çıktısı alt ajanda kalır.
5. Paket ≤ 4 KB ve bağlamı taşır (`bağlam …` satırları, ≤ 1,4 KB): kaynak fikrin özeti, fikrin andığı TASARIM § başlık +
   ilk cümle (en çok 2), maddenin `.py` dosyalarında başlık / kabul sözcüğüne uyan fonksiyonların `dosya:satır ad` yerleri.
   Alt ajan bunlar için keşif okuması yapmaz; yalnız `yerler:` satırındaki satıra gider.

## Gece sürücüsü (`yh kos sur`, MOT-KOS-10)

Yönetici sohbet yok: betik her madde için yeni bir `claude -p --model <m> --effort <e>` oturumu açar (istem stdin'den:
`[ctx:atla]` + paket + sözleşme), çıkışın son satırını `kos kaydet`e verir, `TAMAM` / `TEKRAR` / `TEŞHİS` ile sürer. Bağlam eşiği
kalmaz (her oturum taze). `TEKRAR`da model / efor `kaydet` çıktısındaki değerle yükselir.

- Durur: plan bitti, kişi bekliyor, kapı / engel, teşhis sonrası da kapanmayan ya da teşhisi tanınmayan madde, limit (çıkış ≠ 0 + "usage/rate limit"; madde `[/]` kalır),
  `--azami` tur. Neden son satırda `DUR …` ve olaya yazılır; `yh kos durum` "son çıkış" olarak gösterir.
- Sürekli koşu (MOT-KOS-128, kişi isteği 2026-12-07): `/yh-kos` tek komut, CLI sürücüsü gece kipinde `surekli` açar. Soru,
  sorgu, hazır iş yok, plan bitti, başka oturumdaki madde gibi `DUR`larda çıkmaz: `kos_bosta_bekle` olayı (neden değişince),
  ana makinede ekip dalları alınır, 5 dk uyur, yeniden seçer; `kos durum` "bekliyor (…)" der. Durduran yalnız `yh kos dur --kisi`
  ve sert çıkışlar (`kos.SERT_DUR`: git ihlali, bulunamayan madde, duraklatma, motor kodu değişti → kendini yeniden başlatır).
  Her seçimden ve bekleyişten sonra `kos.kurulum_tazele`: eski / eksik yh kurulumu olan hesapta `kur_kullanici --guncelle`
  (olay `kurulum_tazele`; hata koşuyu düşürmez, `kurulum_tazele_hata`); `[kos] kurulum_tazele = false` kapatır. Her makinenin
  sürücüsü kendi hesaplarını tazeler; ekip çekişiyle gelen kod da kapsanır. `--azami` öntanımı 10000.
- Kullanım limiti (MOT-KOS-12): sürücü `claude -p --output-format stream-json --verbose` çalıştırır, `rate_limit_event`
  satırlarından `five_hour` / `seven_day` (`utilization`, `resetsAt`) okur, `_durum/limit.json`a yazar. `kos sonraki`, biri
  `[kos] limit_esigi` (varsayılan %99) ve sıfırlanmamışken `DUR limit: 5 saat | hafta … sıfırlanma <saat>` verir. `kos sur`
  limite takılınca olay (`kos_limit`, `kos_limit_bekle`) + devir kartı yazar, `resetsAt`'e kadar uyur (+5 sn), o limiti
  sıfırlar ve aynı noktadan sürer (yarıda kesilen madde `[/]` kalır, ilk o sürer). `resetsAt` bilinmiyorsa `DUR limit`.
  Python: `sur(..., uyku=, saat=, bekle=)` enjekte edilebilir. DOĞRULANMADI: olay alan adları (`rateLimitType` / `type`,
  `utilization` 0–1 kesir ya da 0–100, `resetsAt` epoch sn / ms / ISO) gerçek çıktıyla sınanmadı; ayrıştırıcı toleranslı
  (alan yoksa sessiz geçer), `utilization` ≤ 1 kesir sayılır.
- Hesaplar (MOT-KOS-22b): `[kos] hesaplar = ["~/.claude", "~/.claude-ikinci"]`. Alt oturum listedeki ilk kullanılabilir hesabın
  `CLAUDE_CONFIG_DIR`iyle başlar; dizin ya da `.credentials.json` yoksa hesap atlanır, stderr'e `UYARI` yazılır. Ayar yoksa
  bugünkü gibi tek hesap. Limite göre hesap değiştirme ayrı iş.
- Komut: `YH_CLAUDE` ortam değişkeni > `[kos] claude` > `claude` (testte sahte betik). İzin kipi açık verilir:
  `--permission-mode` = `[kos] izin_kipi` (varsayılan `auto`); verilmezse alt oturum her Edit / Bash için onay bekler,
  kişi yok, madde boş geçer (2026-11-26 gözlem: iki deneme "izin yok" ile kapanmadı). `[kos] oturum_sn` oturum zaman aşımı (3600).
- Hafif oturum (MOT-KOS-23b): `[kos] hafif` (varsayılan true) alt oturuma `--strict-mcp-config --disable-slash-commands
  --tools Read,Edit,Write,Bash,Grep,Glob` ekler; MCP / skill / ek araç tanımları açılış token'ına girmez. `yh` komutları Bash
  ile yine çalışır. `--bare` kullanılmaz (yalnız ANTHROPIC_API_KEY okur, abonelik girişi çalışmaz). `hafif = false` eski davranış.
  DOĞRULANMADI: gerçek tek maddede ilk çağrının açılış token'ı önce/sonra (ağ + maliyet; kişi başlatır, `kos kaydet` ölçümü).
- Gözetimsiz kip (MOT-KOS-11): `kos sur` her turda `kos sonraki --gozetimsiz` kullanır. Kişi / korunan yol / kişi kategorisi
  kapısındaki hazır madde `[?]`'ye alınır (karar sorunu açılır), zincir başka hazır maddeyle sürer; `DUR` yalnız hazır madde
  kalmayınca. Cevaplanmış (`karar::`) madde yeniden sorulmaz; onay için maddeye `onay:: kisi` yazılır. Sorular sabah tek turda
  `yh sor bekleyen_sorular`; koşu sonu `_durum/gece_raporu.md` (biten, kapanmayan, askıya alınan, sorular) yazılır ve basılır.
- Gece dalı (MOT-KOS-13, K-0036): `kos sur` başta `yh/gece-TARİH` dalını açar (`git switch -c`, kirli ağaç taşınır;
  zaten gece dalındaysa orada kalır; ad doluysa `-2` …). Her TAMAM madde tek commit: yalnız madde sırasında değişen yollar
  (taban → kaydet), mesajda madde adı + kanıt. Madde öncesi kirli dosya girmez; aynı dosyada önceden değişiklik varsa dosya
  bütün girer. Push yok. Rapor dal adını ve commit listesini verir; kişi sabah inceleyip birleştirir. Kapatma:
  `[kos] gece_dali = false`.
- Oto commit (MOT-KOS-50e, K-0139, K-0140): gündüz koşusunda da her TAMAM madde açık dala tek commit (`yh kos:`; gece
  `yh gece:`); elle `yh bitti` de maddenin dosyalarını commit'ler (`yh elle:`; dosya: oturumun yazı kaydı + `dosyalar::`).
  Harita kasası da girer; sahipsiz ve gizli dosya (`.env`, `credentials`, `*.pem`, `settings.local.json`) girmez, hatırlatılır.
  Push yok. Kapatma: `[commit] oto = false`.
- Kişi düğmesi (F-0026, TASARIM §29): koşu push etmez, ana dala birleştirmez, depo açmaz. Bunlar kokpit düğmesi + onay
  penceresiyle kişinin işidir; düğme kişinin onayı sayılır. Sürücü canlıyken düğmeler ret.
- Koruma (MOT-KOS-50b, K-0141): `git` kancası (PreToolUse Bash / PowerShell) yh projesinde `git stash` (list / show / create
  dışında), dosyalı `checkout`, `restore` (yalnız `--staged` serbest), `reset --hard`, `clean -f`, `switch --discard-changes`
  komutlarını, gizli stash yapan `--autostash`ı, `checkout-index -f` ve `read-tree --reset`i reddeder. Önceden var olan test hatası için `yh kos onceki-test` (HEAD geçici worktree'de). Sürücü her işçiden
  önce `git stash create` ile ağaca dokunmadan koruma noktası alır (`refs/yh-koruma/<zaman>`, son 20); işçi sırasında stash
  sayısı değişir ya da HEAD oynarsa `DUR git ihlali` der, madde `[/]` kalır, nokta adı söylenir.
- Duraklat kancası (MOT-HRT-37b, F-0035): `duraklat` (PreToolUse, tüm araçlar, alt ajan dahil) duraklatılmış madde varken
  tek `yh ara|devam|duraklat …` komutu dışındaki her aracı reddeder (zincir, boru, `$(…)` geçmez). `duraklat_sonra`
  (PostToolUse Bash / PowerShell) `yh ara` yazılınca `continue:false` döner, oturum durur. `yh devam KOD` işareti kaldırır.
- Ara kayıt (MOT-KOS-52c, F-0033): paket `ara kayıt:` satırlarını (son 12) taşır; işçi sözleşmesi anlamlı adımda
  `yh ara KOD "yapılan" --sirada "…"` der. Yeni oturum ya da hesap kayıttan, sohbeti okumadan sürer.
- Önceki iz (MOT-KOS-50d): paket, motorun bulduğu izi taşır (eski `bitti` olayı, commit mesajında kod, kasa dışı kodda kod
  adı); iz varsa işçi önce doğrular, yapılmış işi yeniden yazmaz.
- Telefon bildirimi (MOT-KOS-20e): `[kos] ntfy_konu = "…"` yazılırsa `kos sur` durunca ve soru açılınca konuya kısa ileti gider
  (`ntfy_sunucu` varsayılan https://ntfy.sh). Konu yoksa sessiz; ağ hatası sürücüyü bozmaz. Konuyu yazmak ağ onayıdır. Test: `bildir=` sahte gönderici.
- Sınır: `kos sur` gerçek claude çağırır (ağ + maliyet); kişi başlatır.

## context-mode kancası ve alt ajan istemi (MOT-KOS-28)

- Belirti: kanca Agent istemini değiştirir (istemden önce blok ekler); auto mod onayı düşer, madde başına ana sohbete ~4 KB girer.
- Kural: istemin İLK satırı `[ctx:atla]` (komut adım 2, gece sürücüsü `kos.py` aynısını yapar). Bununla ilk çağrı değişmeden geçer.
- Kalan maliyet: işaret kanca yamasının tanıdığı yerde çalışır; tanımayan kurulumda blok yine eklenir ve ~4 KB ana sohbette kalır.
- Kancayı alt ajanda kapatmak (`~/.claude/settings.json`, eklenti, `.claude/`) kişiye aittir; motor ve ajan dokunmaz.

## Ölçüm (MOT-KOS-23a)

`kos kaydet` madde başına iki sayıyı olaya (`kos_kaydet` / `kos_deneme`) yazar: `arac` (araç çağrısı sayısı) ve `token` (toplam girdi: input + cache okuma + cache yazma). `yh kos durum` son ölçümü, gece raporu madde başına `- Ölçüm <kod>: …` satırını gösterir.

- Gece sürücüsü (`claude -p --output-format stream-json`): `result` olayının `usage`ı; yoksa asistan iletilerinin `usage`ı ileti kimliğiyle tekilleştirilip toplanır. Araç sayısı `tool_use` kimliğiyle tekildir.
- Sohbet içi alt ajan: `kaydet`, `CLAUDE_CODE_SESSION_ID` oturumunun `<oturum>/subagents/*.jsonl` dosyalarından, madde başladıktan sonra yazılanları toplar.
- Okunamazsa olaya `olcum: ölçülemedi` yazılır; sayı uydurulmaz. DOĞRULANMADI: `subagents/` dizin yolu ve satır biçimi gerçek kayıtla sınanmadı (testte sahte kayıt); `result.usage` toplamı gerçek çıktıyla karşılaştırılmadı.

## Büyük madde önce bölünür (MOT-KOS-23e)

`kos sonraki`, yaprak madde `boyut:: L` ise ya da önceki ölçümünde (`kos_kaydet` / `kos_deneme`) `arac` > 25 ise önce `görev: BÖL …` paketi verir (madde başlatılmaz, `kos_bol` olayı yazılır; bir madde bir kez bölünmeye çalışılır). Alt ajan kod yazmaz: `yh ekle - "<başlık>" --ust <ID> --kabul … --dosyalar … --boyut S|M --sade "<düz cümle>"` ile 2-4 alt madde yazar (kabul + dosyalar taşır, ≤ 20 çağrılık) ve tek satır `bölündü: …` döner; `kos kaydet`i işçi değil
sürücü ya da yönetici sohbet verir (MOT-KOS-42: işçi + sürücü çift kaydı sahte "2 deneme kapanmadı" sorunu açıyordu; aynı bölme
turunun ikinci kaydı artık yeniden yazılmaz, deneme sayılmaz). `kaydet`: alt madde varsa `BÖLÜNDÜ` (alt maddeler sürer), yoksa `BÖLÜNMEDİ` (deneme sayılmaz, sonraki paket maddenin kendisi). Gözetimsiz sürücü (`kos sur`) aynı paketi kullanır; `BÖLÜNDÜ` / `BÖLÜNMEDİ` zinciri durdurmaz.

## Teşhis turu (MOT-KOS-43)

İkinci başarısız denemede `kaydet` DUR değil `TEŞHİS <kod>` döner, sorun açmaz. Sonraki `kos sonraki` aynı madde için `görev: TEŞHİS …`
paketi verir (`kos_teshis_paket` olayı; deneme özetleri, kabul, dosyalar; model / efor TEKRAR kademesi). İşçi maddeyi yapmaz,
dosya yazmaz, `yh bitti` / `kos kaydet` / `yh sor` / `yh ekle` çağırmaz; tek satır döner:
`teşhis: <kapı|bağımlılık|büyük|dış|hata|geliştirme> · neden: <düz cümle> [· bagla: <ID>] [· bekle: <ne>] [· plan: <adım> | <adım>] [· soru: … · secenek: A | B · oneri: A]`.
Yönetici bu satırı olduğu gibi `kos kaydet <ID> --ozet`e verir (160 sınırı teşhis satırına uygulanmaz). Motor sınıfı sorun kaydına
(`sinif:` + olay) yazar ve işlemi kendisi yapar:

- kapı: maddeye kişi sorusu (`[?]`, karar sorunu; soru / seçenek yoksa kapı sorusu kalıbı). Kişi yalnız bu sınıfta sorulur;
  `DUR kişi: …` döner, sürücü başka hazır maddeyle sürer.
- bağımlılık: `bagla:` maddesi engel sorununun çözümü olur (bağımlılık + P0). Madde yoksa, bitmişse ya da döngü kurarsa hata.
- büyük: sorun yazılıp hemen kapanır (deneme sayacı sıfır), sonraki paket `görev: BÖL` (önceki bölme denemesi olsa da).
- dış: `dis` sorunu, `bekle::` = `bekle:` (yoksa neden).
- hata: engel sorunu + P0 `Çözüm: …` maddesi, madde ona bağlanır; çözüm bitince sorun kapanır, madde taze denemeyle başlar.
  `plan:` iki adım ya da fazlaysa geliştirme gibi ayrı plan açılır.
- geliştirme (kendini geliştirme, 2026-12-15): madde için önce bir araç / betik / skill / motor yeteneği üretilmeli. Ayrı plan:
  engel sorunu + P0 üst madde `Çözüm: …` (`gelisim:: <kat>`), altında `plan:` adımları (en çok 5, P0, her adım öncekine bağlı);
  madde üst maddeye bağlanır, plan sıranın önüne girer. Son adım bitince üst kendiliğinden biter, sorun kapanır, madde taze
  denemeyle döner. Adım takılırsa onun teşhisi iç içe plan açabilir; 3. kattan derini döngü sayılır: engel sorunu + DUR.
  İşçi eksik yeteneği ilk denemede görürse (dosya yazmadan) aynı satırı `durum:` satırıyla birlikte döner: iki deneme
  beklenmez, plan hemen açılır (`kos_gelisim` olayı).

Teşhis turunda dosya değiştiyse (tur tabanı `<id>#teshis`) ya da satır tanınmazsa eski yol: engel sorunu + DUR. Aynı turun ikinci
kaydı `zaten kaydedildi` döner. Teşhis her sorun döngüsünde bir kez verilir; aynı döngüde iki deneme daha kapanmazsa (örn. büyük teşhisinden sonra
bölünmeyen madde) engel sorunu + DUR.

## Durma

`kisi::`, §8 onayı, korunan yol, kişi kategorisi, plan / dal / kod kapısı, süzgeçten SOR (`[?]`), teşhisi tanınmayan ya da teşhis sonrası yine kapanmayan madde,
ya da sırada hazır madde yok. `onay::` cevabı ret / bekle / şimdilik değil / iptal ile başlıyorsa onay sayılmaz. `oturum:: elle` ya da onay
cevabında "ayrı oturum / açık izin / gece yapılmaz" olan madde onaylı olsa da kos'a girmez (`kapı: kişi (elle oturum)`);
kişinin açık izin verdiği sohbette yapılır (yayın, ağ, geri alınmaz iş; S-0032). Son evre maddesi (yayın, son güvenlik
denetimi; F-0040) proje bitmeden ya da kişi `yh evre ac son` demeden kos'a girmez: onay, cevap ya da istek kapıyı açmaz; kapı
kapalıyken `[/]` kalanı devir kartı `[ ]`'e çevirir; denetimin sorusu, istemi ve kapanışı da kapıyı bekler (TASARIM §5). Bağlam ≥ `[kos] baglam_esigi` (varsayılan %70) durma değil devirdir: `DEVRET` → `yh kos devret`
(aynı anda tek sürücü: kayıttaki sürücü yaşıyorsa `ZATEN SÜRÜYOR`; pid ölmüşse kayıt kapanır, yeniden başlar; takıldıysa
(canlı kayıt `oturum_sn` + 30 dk yazılmadı, limit beklemiyor) eski süreç kapatılır, yenisi başlar: `--zorla` gerekmez). Sürücü ortamında `YH_KOS_SURUCU=1`, ana oturum kimliği yok.

Tek zincir (MOT-KOS-30): iki hesap ya da sohbet + sürücü aynı maddeyi yapmasın diye `kos sonraki` önce `kos_canli.json`a bakar.
Yaşayan sürücü bu süreç değilse `DUR zincir gece sürücüsünde (pid …, hesap …)`; kaydedilmemiş taze madde başka hesabın
sohbetindeyse `DUR … başka hesabın sohbetinde sürüyor`; aynı hesapta başka oturumdaysa (`CLAUDE_CODE_SESSION_ID`) `DUR … başka
sohbette sürüyor`. Kayıt hesap etiketini (`CLAUDE_CONFIG_DIR` dizin adı) ve oturumu taşır. Ölü pid ya da `[kos] oturum_sn`'den
eski kayıt engellemez; sahibi kapandıysa `yh kos sonraki --zorla` devralır.

Yazma kancası (MOT-KOS-31): `hooks/yh_kanca.py yazma`, PreToolUse `Edit|Write|MultiEdit|NotebookEdit`, her hesabın
`settings.json`unda. Aynı koşulda (yaşayan sürücü ya da başka oturumun taze maddesi) yazmayı reddeder; sürücünün alt oturumu
(`YH_KOS_SURUCU`) ve zinciri yürüten sohbet geçer. Bash ile yazma kapsam dışı.

İstek kancası (MOT-KOS-36c): `hooks/yh_kanca.py istek`, UserPromptSubmit. Canlı sürücü `kos` kipindeyse (`kos_canli.json`
`surucu.kip`) kişi yazınca `yh kos dur` işareti yazılır; eldeki madde biter, koşu durur. Gece kipi, ölü sürücü, boş istem ve
sürücünün alt oturumu (`YH_KOS_SURUCU`) dokunmaz.

Bağlam ölçümü (MOT-KOS-20a): `kos sonraki` her çağrıda bu oturumun kaydını okur (`CLAUDE_CODE_SESSION_ID` →
`~/.claude/projects/<kök>/<oturum>.jsonl`, son ana zincir asistan iletisinin `usage` toplamı / pencere). Pencere sessiz
varsayılanla (eski 200000) bulunmaz: `[kos] baglam_token` kesin; yoksa `[kos.pencere_tahmin]` (anahtar model kimliğinin
parçası, örn. `opus = 200000`; en uzun eşleşen kazanır) tahmin diye işaretli yüzde verir; ikisi de yoksa yüzde "bilinmiyor"
(DEVRET yüzdeyle tetiklenmez). Tahmin token'dan küçükse (1M pencere) yine bilinmiyor. Zincir tek turda koştuğu için Stop kancasının `baglam.json`u koşu boyunca bayattır; o yalnız oturum
bilinmeyince (terminal) ve aynı oturumunsa sayılır, başka oturumun değeri yanlış `DEVRET` vermez. Eşik geçildikten sonra
biten ilk maddenin `kaydet`inden sonraki `sonraki` `DEVRET` verir (madde yarıda kesilmez). Durunca:
bekleyen sorular tek turda (`yh sor bekleyen_sorular`), sonra `yh devir` kartı olduğu gibi. Kişi cevaplayınca `/yh-kos` kaldığı
yerden sürer.

## Dış eylem ve tam otonom profil (F-0057, MOT-KOS-100–101)

**Dış eylem maddesi:** `tur:: dis_eylem`; ayrıntı alanları `dis_eylem::` (`yayin|paylasim|para|hesap|gonderim`), `hedef::`,
`tutar::`, `icerik::` (yoksa `sade::`). Onaysızken kapı `kapı: kişi (dış eylem, onay yok)`: koşu maddeyi `[?]` yapar, soru bu
alanların tam metniyle kutuya düşer (öneri "Bekle"), koşu başka hazır maddeyle sürer. Ön cevap bu kapıyı açmaz. Onay tek
eylemliktir: komutta harcanır (`onay::` silinir), sonraki eylem yeniden sorulur; onaydan sonra hedef / tutar / içerik değişmişse
geçmez.

**Kanca (yalnız sürücü işçisi, `YH_KOS_SURUCU=1`; Bash / PowerShell):** `git push` / `send-email`, `gh` yazma komutları, paket ve
imaj yayını, veri gönderen `curl` / `wget` / `Invoke-RestMethod`, posta ve `scp` onaylı dış eylem maddesi yoksa reddedilir (olay
`dis_eylem_red`). Onaylı maddede bile bir komutta birden çok dış eylem varsa hiçbiri çalışmaz. Ayar ya da onay okunamazsa red. Ek
kalıp: `[kurallar] dis_eylem_kaliplari` (düzenli ifade listesi; yerleşiklere eklenir, çıkarmaz). Kanca yalnız kalıba uyanı
tanır: dışa giden iş yine `tur:: dis_eylem` maddesi olarak yazılır.

**Veri ve üretim komutu (MOT-DVR-3b, F-0068):** `DROP` / `TRUNCATE` (DB istemcisine giden), `migrate reset` / `fresh`,
`db:drop` ve üretim işaretli komut (`--prod`, `--env=production`, `NODE_ENV=production`; yerel derleme / test / kurulum hariç)
sürücü işçisinde aynı kapıdan, aynı tek onayla geçer. Elle sohbette yarım hatta tek onaya (`ask`) düşer (olay `veri_onay`).
`-f dosya.sql` içeriği ve kod içinden atılan sorgu tanınmaz.

**Profil:** `[kurallar] profil = "tam_otonom"` (tek tanınan değer; boş = kapalı). Kişi kategorisi kapısı kalkar, `her_zaman_sor`
yerine profil listesi geçer (gizli bilgi, silme, dış eylem sözcükleri; listedeki commit kuralı korunur). Öbür sorularda öneri (yoksa
ilk seçenek) `operator` kararı olarak yazılır ve iş sürer; öneri de seçenek de yoksa ya da madde dış eylemse otonom karar yazılmaz.
Gece koşusu bekleyen soruda durmaz.

**Kayıt:** kapıdan geçen her onay `dis_eylem_onay` olayıdır; `yh yapilanlar` her birini zaman, madde, karar ve onaylanan metinle
gösterir. Olay iznin verildiğini kaydeder, komutun sonucunu değil.

## İkinci ajan (`/yh-ikinci`, F-0022, MOT-KOS-41)

Canlı koşu sürerken kişi seçtiği maddeyi ikinci sohbette yaptırır; koşu durmaz.

- `yh ikinci KOD [--onay]`: canlı `[/]` işlere karşı denetim. RED (çıkış 1): madde yok / bitmiş, canlı işin kendisi, üstü ya da
  altı. UYARI (çıkış 2): aynı alan, ortak dosya, bağımlılık (`dependsOn`); `--onay` olmadan başlamaz. Temiz ya da onaylıysa
  madde bu oturumda `[/]` olur (çıkış 0); onaylı alan / dosya çakışması `basla` engeline takılmaz. `--denetle [--json]` yalnız rapor.
- İkinci sohbet kendiliğinden iş almaz: canlı koşu sürerken ID'siz `yh basla` / `yh kos sonraki` reddedilir, bu yolu gösterir.
- İstek kancası `/yh-ikinci …` istemini ve `[/]` işi olan oturumun (ikinci işin sahibi) istemlerini dur isteği saymaz.
- Sürücü `sahiplik.sec` ile ikinci işi ve onunla çakışan maddeyi geçer.
- Kokpit: seçili maddede "Ajan başlat" `yh ikinci KOD --kos --json` çağırır (terminal yok): red / uyarı panelde (uyarıda onay
  kutusu `--onay` ekler); değilse madde sıranın en önüne girer, sürücü yoksa `/yh-kos` gibi başlar, sürüyorsa ilk boş yuvada alınır.
- Akış (`commands/yh-ikinci.md`): `yh ikinci` → `yh kos yurut KOD --oturum <model>` (bu sohbet ya da alt ajan) → `yh bitti KOD --kanit`.

## Paralel koşu (F-0052, MOT-KOS-70–72)

`.yolharitasi.toml` içinde `[kos] paralel = N` ya da `"oto"` (varsayılan `"oto"`, tavan `[kos] tavan` = 3: çakışmasız iş varsa 2-3 ajan, yoksa 1; seri için `paralel = 1`). `/yh-kos` ve `/yh-kos gece`
ayrı bir bayrak istemez, sürücü ayarı kendisi okur. N > 1 iken sürücü N yuvada (`yuva-1`…) aynı anda iş yürütür:
- Her iş kendi git iş ağacında koşar: `.yh-is/<kod>`, dal `yh/is/<KOD>` (açık dalın HEAD'inden). Harita kasası ana kökte tek kalır.
  Ana disk doluysa `[kos] is_klasoru = "E:/yh-is"` (ikinci disk ya da kişinin kurduğu ağ paylaşımı; göreli yol köke göre):
  yeni ağaçlar `<is_klasoru>/<proje>-<iz>/<kod>` altında açılır (MOT-KOS-105b). Öntanım kapalı; klasör yoksa yaratılmaz,
  iş ana kökte seri yürür. Eski `.yh-is` ağaçları taşınmaz, silinmez; bayat temizlik ikisini de görür.
- Birlikte yalnız çakışmayan işler başlar: ortak `dosyalar` yok, `paralel:: hayir` değil, dosyası bilinmeyen iş tek başına koşar.
- Biten iş açık dala `merge --no-ff` ile birleşir; birleşimden sonra yalnız maddenin doğrulaması koşar, kırılırsa geri alınır.
  Çakışmada birleşim iptal, dal korunur, iş seri (tek başına, ana kökte) yeniden yürür; deneme sayılır.
- Durum: `yh kos durum` yuva başına bir satır verir. Limit gelince yeni iş başlamaz, yürüyenler biter. Dur isteği aynı şekilde.
- Önce `yh kos plan --paralel N` kuru ön izleme verir (hiçbir şey başlatmaz); ortalama genişlik < 1,5 ise kazanç yoktur.
- Kapatma: `paralel = 1` (satırı silmek oto kipe döner). Temiz olmayan iş ağacı silinmez, rapora yazılır.
- Açılış kapısı (MOT-KOS-93d): paralel sınaması (`yh kos sina`) geçmediyse ya da eskidiyse (test / hazırlık komutu
  değişti) ikinci yuva açılmaz, açık `paralel = N` de; koşu tek ajanla sürer, olay `acilis_kapisi`. Hiç sınama yoksa
  kişinin açık sayısı açılır, olay `acilis_sinamasiz` ve durumda uyarı. Kapıyı kaldırmak: `[kos] acilis_kapisi = false`.
- Denetçi satırı: `yh kos durum` son koşu için `denetçi: …` satırı verir: kapı / sınamasız uyarısı, ilk paralel işlerin
  sonucu (`[kos] acilis_izle`, varsayılan 5), çakışma, sağlık onarımı, onarım sınırı sayısı.

## Uzak makine (F-0060, MOT-KOS-102–105)

Kapalı varsayılan. Açmak: kişinin `~/.yolharitasi/makineler.toml` dosyasında `[[makine]]` (ad, ssh, kok, cikti,
yetenek, python, `[makine.yuk]`), projede `[kos] makineler`. Komut: `yh uzak <makine> -- <komut>` (HEAD `yh/uzak/<ad>` dalına,
uzakta ayrı iş ağacı, günlük `<çıktı>/<ad>.log`). Gizli bilgi bulunursa itilmez, kişiye sorulur (`--gizli-izin`).
Uzakta ajan koşmaz (ikinci makinede ajan işi ekip kipi, K-0321).
Yalnız anahtarla SSH (`BatchMode`), uzak kabuk PowerShell (`-EncodedCommand`). Harita, kayıt ve hafıza yalnız ana makinede;
uzağa yalnız kod gider, sonuç geri döner. Ayrıntı: TASARIM §30.

## Test süresi: etkilenen testler, tam takım sürücüde (MOT-KOS-92, K-0236)

İşçi her işte tam takımı koşmaz (ölçüm 2026-12-03: 2188 test 853 sn; iş başına süre medyanı 929 sn).
- Paket `test (N dosya, maddenin dosyalarına bağlı): <komut>` satırı taşır: maddenin `dosyalar`ına doğrudan bağlı test
  dosyaları (modülün noktalı adı, `from paket import … modül`, göreli içe aktarma; Python dışı dosyada dosya adı).
  Uzun liste `.yolharitasi/testler/<id>.txt`'e yazılır, komut `$(cat …)` ile okur. Biçim: `-m unittest discover -s …`
  ya da `pytest`; başka komutta tarifin komutu aynen kalır. İşçi yazdığı / değiştirdiği testi ve dokunduğu başka modülün
  testini listeye ekler. Dolaylı kırık tam takımda çıkar.
  `.py` dosyası içeren işlerde `test_altsurec_kodlama` listeye kendiliğinden eklenir (MOT-VRM-30); `text=True` /
  `universal_newlines=True` olan alt süreç çağrısında `encoding='utf-8'` verilmeli (`errors='replace'` eklenmesi önerilir).
- Tam takım sürücüde: her `[kos] tam_takim_her` (varsayılan 5) kanıtla kapanan işte bir, madde commit'inden sonra HEAD
  geçici worktree'de, arka planda koşar: süreç havuzu, her modül ayrı süreç, aynı anda `[kos] tam_takim_paralel` (yoksa çekirdeğin yarısı, 4–8),
  büyük dosya önce; sonuç satırı vermeyen modül kırık sayılır. Sürücü beklemez, işçinin ağacına dokunmaz. Koşu sonunda biriken iş varsa bir kez daha; gece kipinde sonuç beklenir, gece raporuna girer. Sonuç olay
  `kos_tam_takim` (test, başarısız, süre, sha) ve `yh kos durum` satırı. Kırıksa son işe `hata` sorunu açılır, çözüm
  maddesi zincire girer (aynı düşen liste ikinci kez açılmaz). `tam_takim_her = 0` kapatır; testlerde `YH_TAM_TAKIM=0`.
  Takım ayrı boş bir TEMP ile koşar; tamamlanan koşuda içinde `yh…` / `tmp…` kalırsa olayda `artik`, durum satırında
  `TEMP artığı` yazar ve son işe `hata` sorunu açılır (süren artık ikinci kez açılmaz).
- Yavaş testler (K-0236): uykulu / yük / süre sınırlı testler `tests/ornek.py` `@yavas` ile işaretlenir, yalnız gece
  tam takımında (`YH_YAVAS_TEST=1`) koşar; işçi listesi, gündüz tam takımı ve elle koşu atlar. Yavaş testi değiştiren
  işçi onu `YH_YAVAS_TEST=1` ile koşar. Ölçüm 2026-12-03 (bu makine): seri tam takım 2210 test 893 sn; havuz (4)
  gündüz 194 sn, 0 düşen.

## Davranış testi önce (MOT-DVR-18a)

Testi olmayan Python modülüne dokunan düzeltme maddesi (kırık, `bulundu::`, `ice:: ayikla:…`), `yh yarim sira --uygula`
ile iki alt maddeye ayrılır: önce davranış testi, sonra ona `dependsOn` bağlı düzeltme. Davranış testi turunda işçi yalnız
test yazar; test düzeltmeden önceki kodda geçer, kaynak kod değişmez. Başlanmış (`[/]`) madde ve tanınmayan test komutu
(unittest discover / pytest değil) bölünmez.

## Büyük iş kapanış denetimi (MOT-DVR-19a)

`yh bitti`, maddenin ya da bir üstünün `boyut::`u L / XL ise doğrulama komutlarından sonra, kapatmadan önce diff'i salt
okuma denetçiye (`claude -p`, `yh-denetci` ajanı, yalnız Read / Grep / Glob) verir. İncelenen: commit'lenmemiş fark
(`dosyalar::` yolları, yoksa bütün ağaç; yeni dosyalar dahil, harita kasası hariç), ilk 60 000 karakter istemde, kalanı
denetçi dosyadan okur. Fark yoksa (ör. önce commit edildi) denetim atlanır (`denetim_atlandi`).

- **Madde açık kalır:** güveni ≥ 80 (ya da güven alanı olmayan) ve `dosya:satır` kanıtı dosyada duran bulgu varsa; `borc`
  türünde `<KOD> kapanis-denetimi` sorunu açılır. Düzelt, yeniden `yh bitti`; temiz geçiş sorunu kapatır.
- **Denetçi sonuç vermezse** (zaman aşımı, `claude` yok, JSON liste yok) madde yine kapanmaz.
- **Ayarlar (`[kos]`):** `kapanis_denetimi` (öntanım `true`; `false` kapatır), `denetim_model` (`sonnet`),
  `denetim_sn` (540).
- **Süre:** `yh bitti` denetçiyi bekler, en çok `denetim_sn`. Komutu çağıran aracın zaman aşımı bundan uzun olmalı
  (Bash aracında 600 000 ms). Gerçek denetçi koşusunun süresi henüz ölçülmedi.

## Alt ajan sözleşmesi

Aynısı `.claude/agents/yh-isci.md` gövdesinde (ikisi birlikte değişir); gece sürücüsü `kos.SOZLESME`yi kullanır.

- Giriş: paket. Bütün planı okuma; gerekirse yalnız `yh goster <ID>` / `yh kaynak <ID>`.
- İş: maddeyi yap, testini yaz / çalıştır (paketteki `test` satırı: etkilenen testler; tam takımı koşma, sürücü
  koşar), kanıtla kapat:
  `yh bitti <ID> --kanit "test N/N … / ölçüm … / dosya: …"`. Kanıt uydurulmaz; kapanmıyorsa kapatma, nedenini yaz.
  Çıktı dosyasının varlığı bitti sayılmaz (dosya = başladı): başlığı test isteyen madde yalnız `dosya:` ile, doğrulama
  komutu da yoksa kapanmaz; test N/N, ölçüm ya da commit ekle (MOT-SRG-10d).
- Yasak: commit, push, ağ, paket kurulumu, korunan yollar (`CLAUDE.md`, `.claude/`), maddenin dosyaları dışına yazma
  (yeni test dosyası serbest), başka ajan başlatma, kişiye soru (soru gerekiyorsa `yh sor --kisiye … --dugum <ID>`; `OTONOM` / `CEVAP`
  gelirse durma, o cevapla sür; yalnız `SOR` gelirse dur. Vekil kuralı: `beyin.md`).
- Git: `git stash`, `git checkout -- …`, `git restore`, `git reset --hard`, `git clean -f` yasak (ağaç paylaşılır; kanca
  reddeder). Önceden var olan hata: `yh kos onceki-test`. Pakette `önceki iz` varsa önce doğrula, yapılmışsa yeniden yazma.
- İş ağacı (paralel koşu, `[kos] paralel` > 1): kökte `.yh-yuva` işareti varsa kendi git iş ağacındasın (`.yh-is/<kod>`,
  dal `yh/is/<KOD>`); yalnız orada yaz, ana köke ve öteki iş ağaçlarına dokunma. Commit sürücünün işidir, sen etme; sürücü
  birleştirir. Harita komutları (`yh bitti`, `yh ara` …) kasaya ana kökten yazar, aynen çalıştır.
- Yeni iş bulunursa `yh ekle <alan> "başlık" --bulundu <ID> --sade "<düz cümle>"`.
- Eksik yetenek: madde önce bir araç / betik / skill / motor yeteneği üretmeyi gerektiriyorsa zorlama, dosya yazmadan
  çık; çıkış satırı tek satırda: `durum: kapanmadı · teşhis: geliştirme · neden: <ne eksik> · plan: <adım> | <adım>`
  (en çok 5 adım, 100 karakter sınırı bu satıra uygulanmaz); motor geliştirme planını sıranın önüne koyar, plan
  bitince madde yeniden denenir.
- Güvenlik açığı (MOT-BAS-37c): yolda görülen açık, maddeyle ilgisiz olsa da, geçilmez, hemen kaydedilir:
  `yh sorun <ID> --tur guvenlik --ciddiyet kritik|yuksek|orta|dusuk --baslik "…" --belirti "<yer: nasıl>"`. Gizli değer
  (anahtar, parola) kayda yazılmaz. Öteki ciddiyetler yalnız kayıt, iş sürer; `kritik` maddeyi durdurur: kapatma,
  `durum: kapanmadı` + açığın adı.
- Okuma: fikir / alan notu cat edilmez (`yh goster`); önce `grep -n`, sonra en çok 60 satır `sed`; 300 satırdan büyük dosya bütün
  okunmaz; test çıktısı `-q | tail -20`.
- Çıkış TEK satır: `durum: bitti | kapanmadı | soru` + gerekiyorsa en çok 100 karakter neden / engel. Kanıt `yh bitti`de,
  dosyalar yazma sınırı denetiminde: çıkışa yazılmaz.
- Bitince açıklama: `durum: bitti · <ne yapıldı, ne kazandırdı>`; düz Türkçe, kod bilmeyen anlar, en çok 140
  karakter, madde kodu / dosya yolu / fonksiyon adı yok. `yh kos durum` ve gece raporu bunu madde başına gösterir.
