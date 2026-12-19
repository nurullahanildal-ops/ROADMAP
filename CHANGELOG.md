# Değişiklikler

Her sürümün değişiklikleri burada toplanır; en yeni üstte. Biçim: [Keep a Changelog](https://keepachangelog.com/),
sürüm numarası: [Semantic Versioning](https://semver.org/).

## Sürüm düzeni

- Sürüm numarası tek yerden okunur: `motor/yolharitasi/__init__.py` içindeki `__version__`. Aynı numara
  `pyproject.toml`, `.claude-plugin/plugin.json`, `eklenti/yh-agac/manifest.json` ve `eklenti/yh-harita/package.json`
  içinde de yazar; test (`tests/test_surum.py`) hepsinin eşit olduğunu ve burada o sürümün başlığı bulunduğunu denetler.
- `0.x` döneminde: yeni özellik ya da uyumu bozan değişiklik ikinci haneyi (`0.2.0`), yalnız düzeltme üçüncü haneyi
  (`0.1.1`) artırır. `1.0.0` ile biçim ve komutlar sabitlenir.
- Not / ayar biçimi (`BICIM`) yükselirse sürüm de yükselir ve bu notta "Göç" satırı yazılır: her projede `yh goc`, sonra
  `yh goc --uygula`.
- Yeni değişiklik önce **Yayımlanmamış** başlığına yazılır. Sürüm çıkarken başlık `## [X.Y.Z] — YYYY-AA-GG` olur, numara
  beş dosyada birlikte değişir, commit'ten sonra etiket konur: `git tag -a vX.Y.Z -m "yh X.Y.Z"` ve
  `git push origin vX.Y.Z`. Etiket ve push kişinin işidir.

## [Yayımlanmamış]

### Eklendi

- Proje sohbeti: her yanıtta iş, motor / model ve süre; yapamayan modelden devir zinciri; model iş günlüğü (Qwen4'ün okudukları ve sınavları).
- Çok projeli kokpit: `[[motor]] grup`, `yh proje izin-esitle`, `Grup → Proje` seçici ve `★ Varez-Merkez` görünümü;
  bildirim gelen kutusu (`yh bildirim`, durum çubuğu, bildirimden projeye geçiş) ve `--resume` devamlı proje sohbeti
  (`yh sohbet`). `yh dal-bekci`. `motor/yh_ajan` artık depo dışındaki `01-VAREZ-BEYIN/varez_beyin` paketine yönlendirir.
- Ortak AI ajan yürütme çekirdeği (`motor/yh_ajan/`): Varez (`01-VAREZ-MOTORU`) ve `yh-kos` (`00-YOL-HARITASI`) tek
  stdlib çekirdek üzerinde birleşti. `claude`, `gemini` (`agy` / `gemini` CLI), `codex` (`codex exec --json`), `opencode`
  (OmniRoute + yerel Qwen4 / LM Studio) ve `direct_http` adaptörleri; canlı `AjanOlay` akışı (`kos_canli.json`),
  ortak 6 katmanlı yönlendirici (`k0a_yerel..k3b_codex`, `LOCAL_ONLY` kilidi, $18/$20 bütçe freni), ortak kota defteri
  (`~/.yolharitasi/kota_durumu.json`), `[kos] motor = "oto"` otomatik failover ve `yh ajan yokla|durum|rota` komutları.
- Sarıcı ve alt klasör proje tespiti: `extension.js` (`projeKoku`), `ayar.kok_bul` ve `oto_kur.tespit` artık tek
  projeyi saran klasörlerde (ör. `00-YOL-HARITASI` → `ROADMAP`) ve alt klasörlerde mevcut yol haritası kurulumunu bulur;
  sandbox içi `kisi.toml` izin hatalarında çökmez.

- Codex, Gemini ve OpenCode için `/yh*` komutları: `kur_kullanici.py --saglayici codex|gemini|opencode|hepsi`
  sekiz akışı (`yh`, `yh-kos`, `yh-kur`, `yh-fikir`, `yh-soru`, `yh-sorgula`, `yh-yapilanlar`, `yh-ikinci`) kanonik
  `commands/` + `skills/` metninden üretip kurar. Codex: `~/.codex/skills/<akış>/SKILL.md` + `~/.codex/prompts/<akış>.md`;
  Gemini: `~/.gemini/commands/<akış>.toml` (Gemini CLI, `{{args}}`) + `~/.gemini/skills` + `~/.gemini/config/skills`
  (Antigravity); OpenCode: `~/.config/opencode/commands/<akış>.md` + `skills/`. Claude'a özel araç adları sağlayıcı
  karşılığına çevrilir. Kayıt her sağlayıcının kökünde `yh-kurulum.json`; `--kaldir` yalnız yh dosyalarını siler,
  `--guncelle` (bayraksız) kurulu sağlayıcıları da yeniler. Test: `tests/test_kur_saglayicilar.py`.

- Yerel model ölçümü (P39): `yh yerel yokla` (json_schema desteği, düşünme kapalı yanıt, ekran kartı belleği),
  `yh yerel tablo` (sınıf × model: şema uyumu, doğruluk, süre, bellek; ölçülmeyen hücre "ölçülmedi"),
  `yh yerel sinav --yaz` (sonucu sınıfın `ayar.md`'sine model, doğruluk ve kararlı gerekçe olarak yazar; yalnız tam sınav, `--sinir` ve salt okumada yazmaz). İstekler
  varsayılan düşünme kapalı gider (`[yerel] dusunme = "kapali"`: `reasoning_effort: "none"`; Gemma 4'te çağrı
  ~3 sn'den ~0,6 sn'ye). Ölçüm gemma-4-12b-it-qat: ozetle, bilgi_cikar, durum_anlat, metin_donustur 50/50, yerel
  kullanılır; komut_coz 25/50, sinifla 22/50, eşik altı, yerel atlanır. Karar notu `yol-haritasi/hafiza/`.
- Yerel model yönlendiricisi (P38): `yh yerel calistir | sinav | durum | duzelt | gecmis`. Küçük işler sırayla
  betikle, yerel modelle (LM Studio, OpenAI uyumlu adres, `temperature: 0`, `json_schema`), şema denetimiyle (uymazsa
  bir kez yeniden) ve en son üst motorla çözülür. Sınıflar deponun `yerel/siniflar/` klasöründe: `komut_coz`,
  `ozetle`, `sinifla`, `bilgi_cikar`, `durum_anlat`, `metin_donustur` (her biri 10 örnek + 50 sınav, deponun gerçek
  metninden, kişisel veri yok) ve iskelet `basit_kod`. Doğruluğu ölçülmemiş ya da eşik altındaki sınıfta yerel
  atlanır; sunucu kapalıysa çökmeden üste geçer. Geçmiş ve düzeltmeler `.yolharitasi/onbellek/yerel/` altında;
  düzeltme sonraki istemlere örnek olarak girer. Adres `YH_YEREL_ADRES` > `kisi.toml` `[yerel] adres` >
  `[yerel_servis] lm_studio_adres` > `127.0.0.1:1234`; sunucu şemalı yanıtı desteklemiyorsa `[yerel] kip =
  "yalniz_json"`. `yh saglik` kaçış %20 ve üstündeyse uyarır (`yh doktor` P31'in
  komutudur; çakışmasın diye burada takma ad yok, P31 aynı `yerel.saglik_uyarisi` işlevini çağırır).
- Paralel test çalıştırıcı (`python -m tests.paralel`): her test modülü bir işçi süreçte; Windows CI 28-42 dk'dan ~12 dk'ya.
  `--yeniden N` düşen modülü sonda tek başına yeniden koşar, geçerse "Kararsız (yeniden koşunca geçti)" yazar ve yeşil
  kalır; `--gh` düşen modüle `::error`, kararsıza `::warning` ve adım özeti tablosu yazar; `--ozet` JSON özet. GitHub ve
  Gitea CI bunu kullanır; ruff (0.17.7) ve mypy (2.4.1) sürümleri iki iş akışında sabit.
- Sabah özeti (P11): `yh ozet sabah [--json]` görevlerden, son 24 saatin olay günlüğünden ve soru kutusundan kısa özet
  verir: ilk satır "N şey seni bekliyor" ya da "Seni bekleyen bir şey yok", sonra en çok 5 madde (en acil önce), en
  çok 80 kelime. `yh ozet kur [--kanal]` her gün 08:30 rutini ekler (P10). `--json` sözleşme v1'e eklendi.
- Rutinler (P10): `yh rutin ekle <ad> --zaman "her gun 08:30" --komut "yh …" | --istem "…" [--kanal ntfy|varez]`,
  `listele`, `sil`, `kos`. Zaman: `her gun HH:MM`, `<gün adı> HH:MM`, `her N saat`, `her N dakika`. Kayıtlar
  `yol-haritasi/rutinler.md`'de. `yh rutin kos` dakikada bir vakti geleni koşar (kaçırılan dakikayı 10 dk geriye kadar
  yakalar), aynı rutin aynı dakikada iki kez koşmaz (kilit + son koşu kaydı), her koşu olay günlüğüne yazılır. Komut
  yalnız `yh …` olabilir. Windows görevi `yh rutin gorev` ile gösterilir, `--onay` ile kurulur (kendiliğinden kurulmaz).
- `yh gorevler [--json]` (P08): bütün kayıtlı projelerin (bulunulan proje, şirket deposunda `projeler/` kardeşleri,
  `[[motor]]` kayıtları) açık işleri dört grupta: çalışıyor, seni bekliyor (`[?]`, kutudaki soru, `kisi::`, onay kapısı),
  durdu (`[!]` ya da açık sorun), son 24 saatte biten. Her satırda proje, kod, başlık, neyi beklediği (tek cümle) ve
  son değişiklik. `--json` sözleşme v1'e eklendi (belge ve sözleşme testi).
- Soru kapısı türleri (P23): kutu kaydı `tur` taşır: `bitmis_hal` (kişiye; en az iki seçenek ve öneri yoksa hata),
  `ara_adim` (kişiye gitmez; işçinin ara kaydına "makul varsayılanı seç, gerekçeyi karar notuna yaz, geri alınabilir
  uygula" notu, `yh sor` `ARA` döner), `geri_alinamaz` (her zaman kişiye; önceki karar, otonom kapsam ve vekil
  cevaplamaz). Türü olmayan eski kayıt `bitmis_hal` okunur. `yh sor --soru-turu`; `surucu.md` ve işçi istemine kısa
  bölüm; `yh kutu --json` kayıtları `tur` alanını taşır (sözleşme v1'e eklendi).
- Onay kuralları (P09): `kurallar/onay.md` hangi eylemin kişiye sorulacağını tablo olarak tutar (insan okur, motor
  ayrıştırır). `yayin`, `mesaj_gonder`, `para`, `satin_al`, `sil`, `baski_baslat`, `ana_dala_birlestir`,
  `disari_dosya_paylas` her zaman sorulur ve gevşetilemez; bilinmeyen eylem de sorulur (`onay.gerekli_mi`). Dosya yalnız
  `yh onay degistir <eylem> <sor|sorma>` ile, gerçek terminalde "evet" yazılarak değişir; işçi oturumu reddedilir,
  Claude araçlarıyla ya da komutla yazma kancada reddedilir. `yh onay` kuralları listeler.
- Sürümlü dış sözleşme v1 (P06): `yh sor durum --json`, `yh sor projeler --json`, `yh kutu --json` ve `yh fikir baslat
  --json` (ve `surdur`) her çıktıda `"sozlesme": "v1"` taşır. Alanlar, tipler, örnekler ve hata biçimi
  `docs/sozlesme.v1.md`'de; `tests/test_sozlesme_v1.py` her ucu örnek haritada denetler, alan silinir ya da tipi
  değişirse düşer. Uyumu bozan: `yh kutu --json` artık düz liste değil, `{"sozlesme": "v1", "sorular": [...]}`.
  Okuyucular için `sozlesme.kutu_sorulari` iki biçimi de kabul eder; depoda bu çıktıyı okuyan başka kod yoktu.
- Yedek motor (P04): `[kos] yedek_motor = opencode` iken Claude limiti `[kos] yedek_esigi` (varsayılan %95) ya da
  üstündeyse seçilen madde `boyut:: S | M` ise yedek motorla (OpenCode) koşar; L / XL ve boyutsuz madde Claude limitinin
  açılmasını bekler. Yalnız `yh eval yeterlilik` ile `eval/yeterli.json`'a yazılmış model kullanılır; yoksa S/M de bekler
  ve kişiye soru kutusunda bir kez bilgi gider. Yalıtım (P37) henüz yok: `yalitim_var()` False, yedeğe yalnız
  `dosyalar::` alanı kod kökü içinde göreli olan, dış eylem ve SSH gerektirmeyen iş gider. Yedekte doğrulaması düşen
  madde `claude_bekler:: evet` olur, bir daha yedeğe gitmez. Geçişler `motor_gecis` olayına yazılır. Ayar yoksa
  davranış aynen eskisi. `kos.limit_doldu` isteğe bağlı `esik` alır.
- `yh eval` model değerlendirme (P32). Görev seti deponun `degerlendirme/` klasöründe: depo geçmişinden 10 küçük ve 5
  orta kod görevi, 10 araç çağrısı görevi; her görevde `istem.md`, başlangıç dosyaları, kabul testi ve başvuru çözümü.
  Her görev geçici çalışma ağacında koşar, kabul testi işçi bitince taze kopyalanır. Zaman aşımı görevi `kaldı` yapar,
  koşu durmaz; araç görevinde düz metin araç çağrısı, boş çıktı ya da hiç araç kullanmamak `kaldı`. Sonuç
  (geçti / kaldı, süre, token) `<önbellek>/eval/<tarih>-<motor>.json` (önbellek varsayılan `.yolharitasi/onbellek`).
  `yh eval [--motor claude|opencode] [--model X] [--gorev AD] [--sure SN] [--json]`;
  `yh eval yeterlilik --model X [--sonuc DOSYA]`: araç ≥ 9/10 ve kod ≥ %70 ise model `eval/yeterli.json`'a yazılır,
  düşerse çıkarılır; `yh eval karsilastir A B`.
- `yh motor durum [--json]` (P05): işçi motorlarının hazırlığı, salt okur. OmniRoute `[kos] omniroute_url` (varsayılan
  `http://localhost:20128/v1`) `GET /models`, 3 sn: ayakta mı, kaç model. Anahtar yalnız `OMNIROUTE_API_KEY` ortam
  değişkeninden istek başlığına gider; çıktıya ve günlüğe yazılmaz. OpenCode PATH'te mi; Claude limiti var olan kayıttan
  (`limit_satirlari`, `limit_doldu`), canlı `claude` çağrısı yok.
- İşçi yalıtımı (P37): `[kos.yalitim] acik = true` iken işçi (claude / opencode) iş ağacında, Windows'ta Düşük bütünlük
  düzeyinde ve bir Job Object içinde başlar: yazma yalnız iş ağacına ve geçici klasörüne (depo kökü, ana dal, kullanıcı
  klasörleri işletim sistemince salt okunur), bellek ve süreç sayısı sınırlı, süre aşımında bütün süreç ağacı kapanır.
  Yönetici izni, yeni kullanıcı ya da Windows özelliği gerekmez. Kurulamazsa işçi başlamaz; başka sistemde bekçi (süre
  sınırı + korunan yerde değişiklikte işi durdurma). Ağ sınırı uygulanmıyor (yönetici ister). `yalitim.yalitim_var()`
  (P04 için) ve `yh yalitim [--json]`. Karar notu: `docs/karar-P37-isci-yalitimi.md`.
- İşçi ajan motoru seçilebilir (P03): `[kos] motor = claude | opencode` (varsayılan claude, eski davranış aynen).
  `motor/yolharitasi/ajan_motoru.py`: `ClaudeMotoru` bugünkü `claude -p` oturumu; `OpencodeMotoru`
  `opencode run <istem> --model <sağlayıcı/model> --format json` çalıştırır, NDJSON'dan son metni özet, `step_finish`
  token toplamını kullanım olarak alır; model eşlemesi `[kos] opencode_model_haiku | _sonnet | _opus`. Çıktı Claude
  stream-json sözleşmesine çevrilir: özet, kullanım ve limit ayrıştırması değişmez. Eşleme yoksa işçi başlamaz, neden yazılır.
- `yh geri-al [--son N] [--kimlik E-NNNN] [--liste]` (P29). Eylem kaydı `motor/yolharitasi/eylem.py`:
  `kaydet(ayar, tur, ayrinti, ters)` `_durum/eylemler.jsonl`'a yazar; geri alınamayan eylemde `ters` yok. Sürücünün
  madde commit'leri `git revert --no-edit` tersiyle, `yh ekip al` birleştirmesi tersiz kaydedilir. Seçilen eylemlerden
  birinin tersi yoksa hiçbir şey değişmez; birleştirmeye yalnız `git revert -m 1 <sha>` önerilir. `ters` yalnız
  `git revert` ve `yh` komutu olabilir: force push, `--mirror`, uzak dal silme, `reset --hard` ve benzeri ne kaydedilir
  ne koşulur.
- Bitmiş iş kapısı (P20, `bitis_kapisi.py`): `yh bitti` maddeyi kapatmadan önce bakar: `motor/` değiştiyse `tests/` de
  değişmiş mi, kanıtta test izi (`tests.paralel` özeti ya da unittest `OK`) var mı, kod değiştiyse `CHANGELOG.md`
  `[Yayımlanmamış]` bölümü değişmiş mi, L / XL işte `arastirma::` alanı ya da hafızada maddeyi anan not var mı. Git
  okunamazsa "denetlenemedi" eksik sayılır. `[kos] bitis_kapisi = kapali | uyari | sert`; öntanım `uyari`: madde kapanır,
  eksikler `bitis_eksik` olayına ve çıktıya yazılır. `sert`: eksik varsa madde açık kalır, eksikler sayılır.
- Cihaz başına yuva (P22): `[kos.makine.<ad>] yuva = N` o makinede aynı anda en çok N iş açar (sürücü yuva sayısı da
  N ile sınırlanır); ayar yoksa davranış aynı. Başka çevrim içi düğüm varken yeni iş puanı en yüksek düğüme bırakılır,
  her düğüm yalnız kendine düşeni alır (sahiplik ve force-with-lease değişmedi). Nabzı 10 dakikadır gelmeyen düğümün işi
  için kutuya "devral" önerisi düşer; `[ekip] hizli_devral = "acik"` ise devralınır. `yh is ac <kimlik>` işin iş
  ağacını bulur ve `code "<yol>"` komutunu yazar (çalıştırmaz).
- Düğüm nabzı ve yerleştirme puanı (P21): `nabiz.py` makinenin CPU yüzdesini, boş RAM'ini, GPU boş belleğini (`nvidia-smi`
  yoksa boş), yürüyen işlerini ve kullanıcının başında olup olmadığını (Windows'ta son 2 dk giriş) `dugumler/<makine>.json`'a
  atomik yazar; ekip nabzı aynı ölçümü taşır, eşler tabloya yansır. `yh dugum nabiz [--surekli --aralik 30]`, `yh dugum
  durum`. `koordinator.puan` boş kapasiteye artı, yürüyen işe ve kişi başındayken ağır işe eksi, depo o makinedeyse artı
  verir; gereksinimi karşılamayan, 120 sn'den eski nabızlı ya da GPU'su başka ağır işle dolu düğüm seçilmez.
- İş maliyeti ve günlük bütçe (P27): koşunun her ölçülen denemesi `maliyet.jsonl`'ye motor (claude / opencode / yerel),
  model, madde, girdi / çıktı token'ı, süre ve TL ücretle yazılır; fiyat `[butce.fiyat]`'tan (TL / 1 milyon token), yerel
  motor 0, fiyatı olmayan model "bilinmiyor"; eski oturum satırları okunmaya devam eder. `yh maliyet [--gun 7] [--json]`
  gün ve motor bazında toplar, en pahalı 5 işi gösterir. `[butce] gunluk_tl` / `gunluk_token` dolunca koşu yeni iş
  başlatmaz, kutuya günde tek soru düşer ("Bugünkü bütçe doldu; devam mı, yarın mı?", `tur = bitmis_hal`); ayar yoksa
  davranış aynı.
- Yedek (P28): `araclar/yedek.py al` yol haritasını (hafıza ve kararlar dahil), ayarları (sır satırları çıkarılarak) ve
  beceri listesini tarihli zip olarak `[yedek] hedefler`e yazar; içinde her dosyanın sha256'sı, yanında zipin sha256'sı.
  Erişilemeyen hedef atlanır ve raporlanır; saklama 14 gün / 8 hafta / 12 ay. `dene` son yedeği açar, sha256'ları
  doğrular, açılan kopyada `yh dogrula` koşar, sonucu `.yolharitasi/onbellek/yedek_deneme.json`'a yazar. Zamanlanmış
  görev betiği `araclar/yedek-gorev.ps1` hazır, kurulmaz.
- `yh doktor [--json]` (P31): son tam takım, gece koşusu, takılı işler (`BAYAT_SN`), disk, olay günlüğü boyutu,
  OmniRoute / OpenCode / LM Studio, son yedek ve denemesi tek raporda. Kurulmamış parça "henüz yok" diye yazılır, sorun
  sayılmaz; her sorunun tek satır Türkçe önerisi var, sorunsuzsa "Her şey yolunda". Kritik sorun `kanal.gonder` ile
  kişiye gider (aynı gün aynı sorun bir kez; `--bildirimsiz` kapatır). Denetimler `eko/saglik.py` içinde eklenebilir
  bir listedir (`DENETIMLER`).
- Hafıza etiketi (P12): `yol-haritasi/hafiza` notlarında içerik satırı `[soylendi]` (kişi söyledi / onayladı) ya da
  `[tahmin]` (çıkarım; `(kanıt: …; tarih: …)` ile) taşır. Kural okuyucular (işçi paketindeki dersler, önlem maddesi)
  yalnız `[soylendi]` satırları kural sayar. `yh hafiza ekle --tahmin "…" --kanit "…"`, `yh hafiza onayla <H-NNNN |
  not.md:satır>` (yalnız gerçek terminalde "evet" ile, işçide red), `yh hafiza` (onay bekleyen tahminler). `yh ders
  ekle` yeni dersi `[tahmin]` yazar. Hiç etiketi olmayan eski not geçişe kadar eskisi gibi okunur; `yh hafiza gecis`
  satırlarını tek seferde `[soylendi]` yapar (yedekli), `yh hafiza gecis --geri` geri alır.
- Ajan yönlendirme: işin zorluğuna göre model ve efor kademesi. `.claude/agents/` altına `yh-kosucu` (haiku, low),
  `yh-paketci` (sonnet, medium), `yh-zor` (opus, high), `yh-inceleyici` (opus, high, salt okuma) ve `Explore`
  (haiku, low); kurallar `docs/ajan-yonlendirme.md`'de (CLAUDE.md'den içe alınır). Opus 5.5 oturumu 400 bin belirteçte
  özetlenir (`modelSettings`). Ön bilgiyi `tests/test_ajan_yonlendirme.py` denetler.
- Harita paneli sekmelere ayrıldı (MOT-HRT-55): Pano'da canlı koşu, senden beklenen, nerede kaldık, sorunlar, yol haritası
  ve ayrıntı birlikte; Genel bakış, Projeler, İşler ve kararlar, Araçlar ve Komutlar ayrı sekmede, paneller tam boy okunur.
  Sekmeler okla gezilir, son açılan sekme saklanır. Ekosistem Haritası artık çizilir (cytoscape panele yükleniyor), eklenti
  güncellenince panel eski betiği önbellekten almaz.
- Yarım hatta tek onay turu (MOT-BAS-26c): kişili adımlar `--tur` ile sorusunu erteler, `yh yarim tur` amaç, taban
  komutları, bulgular, boşluk ve ayıklama onaylarını tek soruda sorar; cevapsızken kod kapısı kapalı, cevap gelince zincir sürer.
- Yarım hatta sorgu kendiliğinden (MOT-BAS-26d): mimari bulgulardan sonra `yh sorgula tara | paket | bulgu | uygula --tur`
  zincir adımı; anlam soruları tek onay turuna girer, açık KRİTİK sorgu bulgusu varken kod kapısı kapalı.
- Harita paneli kendiliğinden güncel kalır: her panel düğmesinden sonra, commit / birleştirme / dal değişiminde
  (`.git/logs/HEAD`), panel ya da pencere öne gelince (30 sn'den eskiyse) harita yeniden üretilir; istekler tek üretimde
  birleşir. Yenile düğmesine basmak gerekmez.
- Panelde "Buradasın"a tık aktif işin tanımını Ayrıntı panelinde açar; madde adı / kodu bağlantıları notu editörde değil
  görev tanımını panelde gösterir ("VS Code'da aç" ve ↗ editörde açar).
- Kanıttaki dosya adları tıklanır, depo içindeki dosya editörde açılır. Koşu sonundaki "N dosya commit'lenmemiş" satırı
  açılınca dosyaları listeler.
- Kenar kokpitte şu anki ve sıradaki işlere tık haritayı açıp o işin tanımını gösterir.
- Kurulu panel depodakinden eskiyse durum çubuğunda "⚠ eklenti eski" görünür; tık `yh: Eklentiyi güncelle`.

### Düzeltildi

- `yh guncelle`: depo katmanı `güncel` görünse de uzak artık yoklanır (uzaktaki yeni commit kaçmıyordu).
- Koşu: `motor = oto` kipinde Claude kullanım sınırı yeniden tanınır; yalıtım reddi motor değiştirmeden, gerçek nedeniyle döner.
- Testler güncel tasarıma eşitlendi; ortak beyin kaynağı (`eko/beyin/GENEL.md`) kopyasıyla aynı.
- Yerel model: `ozetle`, `bilgi_cikar`, `durum_anlat`, `metin_donustur` Qwen4 ile ölçüldü (50/50); `yh` becerisine angarya kuralı.
- `test_canli` kasa kopyası yarış testi yavaş CI'da ilk kopyayı yazıcının ilk olayından önce alıp `olaylar.jsonl` bulamıyordu
  (CI 3.11, #38): test önce ilk olayı bekler; yarış yine kopya ile yazıcı arasında sınanır.
- Ara kayıt madde kimliğiyle yazılır: eşzamanlı döngünün canlı çakışma / yazma sınırı / denetlenemedi kayıtları, sahte
  engel teşhisi ve birleşim çakışması kodla (`BE-KOS-1.md`) yazıyordu, paket kimlikle (`be-kos-1.md`) okuyordu. Windows
  harf ayırmadığından görünmüyordu; Linux'ta işçi "sırada" notunu hiç görmezdi.
- Linux'ta zombi süreç canlı sayılmaz (`olay.pid_canli`): sahibi ölmüş ama toplanmamış kilit bayat sayılır.
- Harita notu atomik yazılır (`bicim.not_yaz`): paralel yuvada okuyucu yarım not görüp "madde yok" sanıyordu (CI, PR #30).
- Canlı koşu kaydı (`kos_canli.json`) Windows'ta yer değiştirirken okuyucu boş kayıt görüyor, yazıcı tek denemede
  vazgeçiyordu: yuva özeti boş görünüyor, oku-değiştir-yaz çağıranları öteki alanları silebiliyordu. Okuyucu ve
  yazıcı kısa arayla yeniden dener; dosya gerçekten yoksa okuyucu beklemeden boş döner.
- Kilit adaleti (`test_olay_kilit` CI 3.12 düşüşü): bırakan yeniden isterken bekleyene sıra verir (bekleyen yokken
  gecikme yok); kilit dosyasının bayat okuması seyrekleşti.
- Windows'ta not yer değiştirirken okuyucu hedefi bir an "yok" görüyordu (CI, Python 3.11): okuyucu, yazıcının
  geçici dosyası duruyorsa yeniden dener; gerçekten olmayan not eskisi gibi hemen hata verir.
- Paralel koşuda kaybolan `[x]` (P02, test_limit_dur_71d kararsızlığı): sürücünün bazı yolları harita notunu kilitsiz
  oku-değiştir-yaz yapıyordu (`kos._sonraki` geri bırakma, `_ssh_elle_isaretle`, `_sinir_genislet` → `islem._kutu` /
  `_alan`; ayrıca `suzgec` soru alanları, `guvenlik_paket`, `sonmadde.kurulum_sor`, `kapanis.bulunanlar`,
  `brandkit_surum.bagla`, `hat.maddeler_sor`). Okuma ile yazma arasında öbür yuvanın `yh bitti` yazısı gelirse eski not
  geri yazılıp `[x]` siliniyordu. `olay.harita_kilidi` (aynı iş parçacığında iç içe alınabilir) eklendi; bu yollar notu
  kilit alındıktan sonra okur. Testlerde `YH_KILIT_DENETIMI=1`: kilitsiz alan notu yazısı hemen `YhHata` verir.
- Paralel koşuda iş birleşimi yükte düşmüyor: sürücü commit'inden sonra sahnede sürüm kalıyor, sonraki her `git merge`
  "local changes would be overwritten" ile başlamıyordu (test_denetci_93a ara sıra düşüyordu). İki yoldan kalıyordu:
  `git commit --only` dosyayı iki kez okur, öbür yuva olay günlüğüne o arada yazınca commit'e girmeyen sürüm sahnede kalır;
  `git add` öbür yazar dosyayı açık tutarken ("Permission denied") yarıda düşer, yarım sahne kalır. Sürücü, harita ve
  `yh gonder` commit'i, commit başarılı da olsa düşse de yolların sahnesini HEAD'e eşitler; eşitlenemezse
  `kos_indeks_esitlenemedi` olayı yazılır.
- Gece bekçisi (`kos.bekci`) sürücünün kimlik denetimini (`dogum`) devrede ve takılma denetiminde aynı işlevle yapar;
  iki test sahte süreç numarasının kimliğini gerçek sisteme soruyordu, CI'da o numarada başka süreç olunca düşüyordu.
- `yh guncelle` ekip üyesinin iş dalında (`yh/laptop/...`) durmaz: uzakta izlenen dal yoksa `origin/main` bu dala
  birleştirilir ("git pull --ff-only başarısız: set-upstream-to" diye duruyordu).
- Eklenti güncellenip pencere yeniden yüklenmeden açılan panelde de Ekosistem Haritası çizilir: çizim kütüphanesi
  sayfada yoksa panel onu kendisi yükler ("çizim kütüphanesi bu sayfada yüklü değil" kalıyordu).
- Öbür makineyi bekleyen gece koşusu da uzak ana dalı alır ve durum satırında güncel bekleme nedenini gösterir
  (laptop "sırada hazır madde yok" diye beklerken ana dalı almıyor, eski "1 soru bekliyor" nedenini gösteriyordu).
- Ana makine boşta beklerken uzak ana dalı da alır: başka oturum ana dala bir maddeyi kapatıp itince sürücü eski
  haritayla "2 deneme kapanmadı" diye bekliyor, ekip dalını birleştirip itmesi de reddediliyordu.
- Telefon kutusu (`yh kutu`) bayat kalmaz: soru haritadan cevaplanınca kutudaki kaydı da kapanır; `yh kutu` maddesi artık
  soru beklemeyen kayıtları kapatır. Haritadan cevaplanmış soruya geç gelen telefon cevabı hata vermez.
- Koşu sonu düğmesinden (Commit et, birleştir, push, depo) sonra panel eski veriyi gösteriyordu ("Koşu sonu (13)" kalıyordu):
  `yh commit | birlestir | push uygula` ve `yh depo ac` bitince harita verisini yeniler.
- Koşu sonu düğmeleri 60 sn'de kesilmez (10 dk sınır); geçen süre düğmede, sonuç düğmenin yanında yazar. Başarılı cevap ve
  koşu sonu işlemi ayrıca bildirim açmaz.
- Commit önerisi yeni biten işin dosyasını (ör. `docs/TASARIM.md`) aynı dosyayı listeleyen eski maddenin commit'ine
  veriyordu; artık en son biten madde sahiptir. `dosyalar::` alanı olmayan kapanmış maddenin kanıtında yazan dosya da
  o maddeye bağlanır (eskiden kaynak sahipsiz kalıyor, testi başka commit'e girip HEAD kırık kalıyordu).

### Kaldırıldı

- Obsidian parçaları (`yh-agac` eklentisi, `Harita.canvas`, `obsidian://` açma); not okuma, bağ gezintisi, arama ve canlı adımlar
  harita paneline taşındı (F-0019). Notlar düz md kalır.

## [0.1.0] — yayımlanmadı (ilk sürüm, etiket `v0.1.0` bekliyor)

Biçim: `BICIM = 1`.

### Eklendi

- `/yh` komutu ve motor: kaldığın yer, sıradaki iş, kanıtla kapanış ve SONRAKİ ADIM (devir) kartı. Harita Obsidian
  notlarında durur, durumu motor tutar.
- Yeni proje başlangıç hattı: amaç ve kapsam, benzer yazılım, kararlar, dallar, maddeler, dosya düzeni; plan bitmeden kod
  başlamaz (kod kapısı).
- Yarım projeye kurulum: salt okuma keşif, var olan planların maddeye çevrilmesi; onaysız dosya yazılmaz.
- Gece koşusu: maddeler alt ajan zinciriyle sırayla yürür; model ve efor seçimi, limitte bekleme, sabah raporu ve toplu
  soru.
- Roadmap notu, soy ağacı (`Harita.canvas`), bitiş tahmini ve HTML harita / VS Code eklentileri.
- Kanıt denetimi (commit, test, ölçüm), toplu soru, fikir hattı ve proje içi ders hafızası.
- Kullanıcı düzeyi kurulum (`kur.py`), güncelleme (`--guncelle`), kaldırma (`kur_kullanici.py --kaldir`) ve biçim göçü
  (`yh goc`).
- Linux, macOS ve Windows başlatıcısı (`py` / `python3` seçimi); GitHub Actions ile Windows ve Ubuntu'da test, ruff, mypy.
- Yayın paketi için gizlilik denetimi; Türkçe ve İngilizce README.
