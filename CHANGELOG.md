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
