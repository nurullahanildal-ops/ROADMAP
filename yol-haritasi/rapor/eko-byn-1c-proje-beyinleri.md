# EKO-BYN-1c: proje beyni fark önerileri

Tarih: 2026-12-11. Hiçbir proje dosyasına yazılmadı. Her projeye yazma ayrı kişi onayı ister.
Öneriler kopya üzerinde `eksik_bolumler` ile sınandı: uygulanınca 14 projede on bölümün tümü var.

## Özet

| Proje | Şimdi | Öneri sonrası |
|---|---|---|
| yol-haritasi | 22 satır, 10 bölüm eksik | 62 satır |
| VAREZ motoru | 77 satır, 10 bölüm eksik | 117 satır |
| FiveM-Dev (GTA 5 kıyafet) | 171 satır, 9 bölüm eksik | 203 satır (sınır 150 üstü) |
| XR çalışma alanı | 37 satır, 10 bölüm eksik | 73 satır |
| Varez Modelleme Agent | 48 satır, 10 bölüm eksik | 80 satır |
| Varez Robotics | 16 satır, 9 bölüm eksik | 52 satır |
| VarezEternalcom | 23 satır, 10 bölüm eksik | 59 satır |
| VarezIntercomApp | 44 satır, 10 bölüm eksik | 84 satır |
| VarezVoiceControl | CLAUDE.md yok | yeni dosya, 41 satır |
| varez-spatial-interface | CLAUDE.md yok | yeni dosya, 41 satır |
| varez-atolye | CLAUDE.md yok | yeni dosya, 41 satır |
| Video editör | CLAUDE.md yok | yeni dosya, 41 satır |
| kayseri lojistik web site | CLAUDE.md yok | yeni dosya, 41 satır |
| Onur BukalemunColors | CLAUDE.md yok | yeni dosya, 41 satır |

## Uygulamadan önce bilinmesi gerekenler

- `yh eko beyin denetle` şu an yol haritası dışındaki projeleri bulamıyor: ayardaki `[[motor]]` yolları taşınmadan önceki düzene göre. Bu raporun sayıları klasörler elle verilerek ölçüldü.
- Genel beyin, proje deposu içinden açılan oturumda yüklenmiyor (S-0233, EKO-BYN-7a). O çözülene kadar proje dosyalarındaki ortak kurallar (dil, onay) silinmemeli; bu yüzden öneriler yalnız ekleme ve başlık adı düzeltmesi.
- Başlık adı değişiklikleri yalnız denetim şablonuna uymak için; içerik aynı kalır.
- Yeni dosyalar README ve klasör içeriğinden çıkarıldı; derleme ve test komutları çalıştırılmadı.
- «XR çalışma alanı» ve atölye gibi küçük projelerde dosya bilerek kısa tutuldu.
- Eski yedek kopyalar (`90-YEDEKLER/`) ve üçüncü taraf klonlar kapsam dışı.

## yol-haritasi

```diff
--- CLAUDE.md
+++ CLAUDE.md (öneri)
@@ -22,0 +23,40 @@
+
+## Amaç
+
+Yol haritası skill'i ve motoru (`yh`): planı, sırayı ve kanıtı tutar.
+
+## Mimari
+
+`motor/` komutları `yol-haritasi/` kasasını okur ve yazar; skill ve kancalar aynı komutları çağırır.
+
+## Yığın
+
+Python 3.11+, yalnız standart kitaplık.
+
+## Giriş noktaları
+
+`py -3.12 -m yolharitasi …` (`motor/` PYTHONPATH'te).
+
+## Modüller
+
+`motor/yolharitasi/` çekirdek ve `eko/`; `skills/` skill'ler; `tests/` testler; `araclar/` betikler.
+
+## Kritik dosyalar
+
+`.yolharitasi.toml` (ayar), `docs/TASARIM.md` (tek tasarım kaynağı), `.claude/` (korunan).
+
+## Bağlı projeler
+
+Haritayı kullanan öteki projeler (`.yolharitasi.toml` taşıyanlar).
+
+## Komutlar
+
+Test: `py -3.12 -m unittest discover -s tests -t .` · denetim: `uvx ruff check .`, `uvx --python 3.12 mypy motor`.
+
+## Kurallar
+
+Üstteki maddeler bu projenin kurallarıdır.
+
+## Durum
+
+`yh` kaldığımız yer; sıradaki iş `yol-haritasi/` haritasından.
```

## VAREZ motoru

§11'deki `C:\Projeler\…` yolları eski: Eternalcom, Quest alanı ve yol haritası artık çalışma merkezinin altında. Satırlar kişisel yol da içerdiği için fark burada verilmedi; yeni yerler `02-PROJELER/` ve `00-YOL-HARITASI/ROADMAP`.

```diff
--- CLAUDE.md
+++ CLAUDE.md (öneri)
@@ -77,0 +78,40 @@
+
+## Amaç
+
+Yerelde çalışan kişisel AI işletim sistemi.
+
+## Mimari
+
+Metin → görev → cevap çekirdeği (`varez/core`); ajanlar, araçlar ve arayüzler bunun üstünde.
+
+## Yığın
+
+Python 3.12 (`pyproject.toml`).
+
+## Giriş noktaları
+
+`python -m varez doctor | ask | chat`.
+
+## Modüller
+
+`varez/` çekirdek ve alt paketler, `apps/` uygulamalar, `ui/web` arayüz, `tools/` denetim betikleri, `skills/` beceriler.
+
+## Kritik dosyalar
+
+`docs/PHASE_STATE.yaml` (faz durumu), `VAREZ_FINAL_ROADMAP.md`, `.claude/` (korunan).
+
+## Bağlı projeler
+
+Yol Haritası; Eternalcom (aşağıda «Bilinen proje yolları»); 3B departmanı ve atölye.
+
+## Komutlar
+
+`python -m unittest discover -s tests -t . -v`
+
+## Kurallar
+
+Yukarıdaki numaralı bölümler.
+
+## Durum
+
+Sıradaki iş `docs/yol-haritasi/` (`yh`).
```

## FiveM-Dev (GTA 5 kıyafet)

Dosya sınırın üstünde; kısaltmak (ayrıntıyı `docs/` altına almak) ayrı karardır. `AGENTS.md`'ye aynı değişiklik gerekir.

```diff
--- CLAUDE.md
+++ CLAUDE.md (öneri)
@@ -71 +71 @@
-## Değişmez kurallar (özet — tamamı FIVEM_SETUP_PROMPT.md Bölüm A)
+## Kurallar: değişmez (özet — tamamı FIVEM_SETUP_PROMPT.md Bölüm A)
@@ -171,0 +172,32 @@
+
+## Mimari
+
+Blender + Sollumz → YDD/YTD → doğrulama → paket → yerel test sunucusu.
+
+## Yığın
+
+Blender (Python), PowerShell betikleri, FXServer.
+
+## Giriş noktaları
+
+`scripts/pipeline/`, `scripts/blender/`, `server/start_txadmin.ps1`.
+
+## Modüller
+
+Üstteki «Klasör haritası».
+
+## Kritik dosyalar
+
+`PROJECT_CONFIG.md`, `AGENTS.md` (bu dosyayla aynı kalmalı), `server/` ayarları.
+
+## Bağlı projeler
+
+yok
+
+## Komutlar
+
+`scripts/pipeline/validate_clothing.ps1`, `validate_addon_pack.py`, `deploy_build.ps1`.
+
+## Durum
+
+`SETUP_LOG.md`.
```

## XR çalışma alanı

```diff
--- CLAUDE.md
+++ CLAUDE.md (öneri)
@@ -26 +26 @@
-## Sınırlar
+## Kurallar ve sınırlar
@@ -37,0 +38,36 @@
+
+## Amaç
+
+Meta Quest 3 için birlikte uygulama geliştirme alanı.
+
+## Mimari
+
+PC'deki araç, başlığa adb ile bağlanır; uygulama WebXR ya da Android paneli olarak çalışır.
+
+## Yığın
+
+Python 3.10+, Node 20+, Android SDK, JDK 17+, three.js, Vite.
+
+## Giriş noktaları
+
+`tools/quest.py`.
+
+## Modüller
+
+`tools/` bağlantı ve derleme, `templates/` iki şablon, `apps/` uygulamalar, `runtime/` yerel durum.
+
+## Kritik dosyalar
+
+`tools/quest.py` (paket sınırını uygular), `tools/build-apk.ps1`.
+
+## Bağlı projeler
+
+VAREZ isterse bu araçları çağırır.
+
+## Komutlar
+
+`python tools/quest.py status | connect | new | build | install | run | logcat`.
+
+## Durum
+
+Bu alanda harita yok; son iş depo geçmişinden okunur.
```

## Varez Modelleme Agent

```diff
--- CLAUDE.md
+++ CLAUDE.md (öneri)
@@ -29 +29 @@
-## Değişmezler
+## Kurallar (değişmezler)
@@ -45 +45 @@
-## Harita
+## Modüller (harita)
@@ -48,0 +49,32 @@
+
+## Amaç
+
+3B tasarım departmanı: fikir, fotoğraf ya da taramadan baskıya hazır dosya.
+
+## Mimari
+
+Orkestratör oturumu işi skill ve alt ajanlara dağıtır; durum proje dosyalarında tutulur.
+
+## Yığın
+
+Python 3.12, OpenSCAD, Blender, Bambu Studio, MCP sunucuları.
+
+## Giriş noktaları
+
+`varez.cmd` (`scripts/varez.py`).
+
+## Kritik dosyalar
+
+`program/v2_durum.json`, `config/`, `references/original/` (salt okunur).
+
+## Bağlı projeler
+
+`varez-atolye` (Atölye taşıması), ortak BEYİN kasası.
+
+## Komutlar
+
+`py -3.12 -m unittest discover -s tests`; CLI yukarıda.
+
+## Durum
+
+Aktif projenin `PROJECT_STATE.md` dosyası ve `program/v2_durum.json`.
```

## Varez Robotics

```diff
--- CLAUDE.md
+++ CLAUDE.md (öneri)
@@ -16,0 +17,36 @@
+
+## Amaç
+
+VS Code + Claude Code ile Arduino geliştirme merkezi.
+
+## Mimari
+
+Sketch derlenir, simüle edilir, onayla karta yüklenir (`docs/ARCHITECTURE.md`).
+
+## Yığın
+
+Arduino (Leonardo birincil, Uno R3), PowerShell, Wokwi.
+
+## Giriş noktaları
+
+`scripts/compile.ps1`, `scripts/upload.ps1`.
+
+## Modüller
+
+`firmware/`, `simulation/`, `hardware/`, `scripts/`, `docs/`.
+
+## Kritik dosyalar
+
+`scripts/upload.ps1` ve `.claude/` (fiziksel işlem onayı), `docs/ELECTRICAL_SAFETY.md`.
+
+## Bağlı projeler
+
+yok
+
+## Komutlar
+
+`scripts/compile.ps1 -Sketch <ad> -Board all`, `scripts/doctor.ps1`.
+
+## Durum
+
+`progress.md`, `.memory/INDEX.md`.
```

## VarezEternalcom

**Koruma açığı:** salt okunur kuralı, `settings.json` yasakları ve `guard.mjs` eski mutlak yolu tanıyor; depo taşındığı için yeni mutlak yol korunmuyor (güvenlik sorunu olarak kaydedildi).

```diff
--- CLAUDE.md
+++ CLAUDE.md (öneri)
@@ -3 +3 @@
-## Kalıcı kurallar
+## Kurallar (kalıcı)
@@ -6 +6 @@
-- Eski repo `C:\Projeler\VarezIntercomApp` SALT-OKUNURDUR: dosya oluşturma/değiştirme/silme, build, test, commit, checkout, stash, firebase komutu yok. Yalnız okuma amaçlı `git status/rev-parse/log/branch` serbest. Karar: D-001.
+- Eski repo `..\VarezIntercomApp` (kardeş klasör) SALT-OKUNURDUR: dosya oluşturma/değiştirme/silme, build, test, commit, checkout, stash, firebase komutu yok. Yalnız okuma amaçlı `git status/rev-parse/log/branch` serbest. Karar: D-001.
@@ -23,0 +24,36 @@
+
+## Amaç
+
+Motosiklet ve konvoy sürücüsü uygulamasının temiz yeniden kurulumu.
+
+## Mimari
+
+Kotlin Multiplatform; ortak arayüz `commonMain`; arka uç Node/TypeScript (`docs/plan/`).
+
+## Yığın
+
+Kotlin, Compose Multiplatform, Node/TypeScript.
+
+## Giriş noktaları
+
+`tools/orchestrator/orchestrate.mjs`.
+
+## Modüller
+
+`docs/ai/` durum, `docs/plan/` ana plan, `docs/discovery/` eski kod incelemesi, `tools/` otomasyon.
+
+## Kritik dosyalar
+
+`tools/orchestrator/guard.mjs`, `.claude/settings.json`, `docs/ai/DECISIONS.md`.
+
+## Bağlı projeler
+
+VarezIntercomApp (eski depo, salt okunur).
+
+## Komutlar
+
+Faz komutları `docs/ai/AUTOMATION.md`.
+
+## Durum
+
+`docs/ai/PROJECT_STATE.md`.
```

## VarezIntercomApp

«Repo» satırındaki yerel yol eski (`C:\Projeler\…`); yeni yeri `02-PROJELER/VarezIntercomApp`. Satır uzak depo hesabı içerdiği için fark burada verilmedi.

```diff
--- CLAUDE.md
+++ CLAUDE.md (öneri)
@@ -44,0 +45,40 @@
+
+## Amaç
+
+Motosiklet ve konvoy sürücüleri için topluluk, canlı harita ve sürüş ekranı.
+
+## Mimari
+
+Android + KMP; arka uç Firebase (ayrıntı `docs/ai/ARCHITECTURE.md`).
+
+## Yığın
+
+Kotlin, Gradle, Compose, Firebase Cloud Functions, Xcode (iOS kabuğu).
+
+## Giriş noktaları
+
+`app/` (`MainActivity`), `iosApp/`.
+
+## Modüller
+
+`varez-core-*`, `varez-feature-*`, `varez-map-*`, `shared-*`; tam liste `settings.gradle.kts`.
+
+## Kritik dosyalar
+
+`firestore.rules`, `database.rules.json`, `settings.gradle.kts`, `shared-map-ui` podspec.
+
+## Bağlı projeler
+
+VarezEternalcom bu depoyu salt okunur kaynak olarak kullanır.
+
+## Komutlar
+
+`scripts/vpos/run-all-validators.ps1`; liste `docs/ai/ARCHITECTURE.md` §8.
+
+## Kurallar
+
+Üstteki git, doğrulama ve kod kuralları.
+
+## Durum
+
+`docs/ai/PROJECT_STATE.md`, `CURRENT_TASK.md`.
```

## VarezVoiceControl (yeni dosya)

```markdown
# VarezVoiceControl

## Amaç

Windows için yerel, profil tabanlı mikrofon işleme uygulaması; ses bilgisayardan çıkmaz.

## Mimari

DSP çekirdeği → WASAPI motoru → WPF arayüzü; VAREZ yalnız yerel kontrol soketinden sürer.

## Yığın

.NET 10, WPF, NAudio, RNNoise.

## Giriş noktaları

`src/Varez.Voice.App`.

## Modüller

`Varez.Voice.Core` DSP ve profiller; `Varez.Voice.Audio` motor ve cihazlar; `Varez.Voice.App` arayüz.

## Kritik dosyalar

Ses yolu (kilitsiz tampon; disk, ağ, kilit ve bellek tahsisi yok), `ControlServer.cs`.

## Bağlı projeler

VAREZ motoru (Cihazlar sekmesi).

## Komutlar

`dotnet build VarezVoiceControl.sln -warnaserror`, `dotnet test VarezVoiceControl.sln`.

## Kurallar

Gerçek zamanlı kurallar `README.md`'de.

## Durum

`README.md` ve depo geçmişi.
```

## varez-spatial-interface (yeni dosya)

```markdown
# varez-spatial-interface

## Amaç

Uzamsal arayüzün dar dilimi için ölçüm iskeleti; mimari kararı değildir.

## Mimari

Tek `Canvas` (`frameloop="demand"`) üstünde React arayüzü.

## Yığın

Vite, TypeScript, React, three, Vitest.

## Giriş noktaları

`index.html`, `src/main.tsx`.

## Modüller

`src/` (core, scene, xr, arayuz, merkez, gorevler, text), `contracts/`, `measure/`.

## Kritik dosyalar

`package-lock.json`, `measure/tools/` kapıları, `LICENSES.md`.

## Bağlı projeler

VAREZ motoru (MADR-022).

## Komutlar

`npm run dev | build | typecheck | test | license-gate`.

## Kurallar

Testler yalnız `npm run test`; `npx vitest` kullanılmaz.

## Durum

`README.md` ve depo geçmişi.
```

## varez-atolye (yeni dosya)

```markdown
# varez-atolye

## Amaç

VAREZ'in 3B departmanı Atölye V2 için ayrı depo.

## Mimari

Henüz kod yok.

## Yığın

Henüz seçilmedi.

## Giriş noktaları

yok

## Modüller

yok

## Kritik dosyalar

`.gitignore` (gizli bilgi ve model ağırlığı girmez).

## Bağlı projeler

Varez Modelleme Agent, VAREZ motoru.

## Komutlar

yok

## Kurallar

Taşıma modül modül, her adım ayrı onay; asıl dosyalar silinmez.

## Durum

Yalnız koruma adımı (D1) yapıldı.
```

## Video editör (yeni dosya)

```markdown
# Video editör

## Amaç

Remotion ile video üretimi.

## Mimari

React bileşenleri kare kare videoya çevrilir.

## Yığın

Remotion 4, React 19, TypeScript, Tailwind 4.

## Giriş noktaları

`my-video/src/index.ts`.

## Modüller

`my-video/src/Root.tsx`, `Composition.tsx`.

## Kritik dosyalar

`my-video/package.json` (Remotion sürümleri birlikte yükselir).

## Bağlı projeler

yok

## Komutlar

`npm run dev | build | lint` (`my-video/` içinde).

## Kurallar

Yalnız bu projeye özel kural henüz yok.

## Durum

Başlangıç şablonu; depo değil.
```

## kayseri lojistik web site (yeni dosya)

```markdown
# kayseri lojistik web site

## Amaç

Lojistik firmasının WordPress sitesini analiz etme ve yenileme.

## Mimari

Canlı WordPress; yerel kopyada tema geliştirilir ve sınanır.

## Yığın

WordPress, PHP, MariaDB, Polylang.

## Giriş noktaları

`gelistirme/baslat-yerel.cmd`.

## Modüller

`analiz/`, `gelistirme/`, `gecis/`, `seo/`, `onizleme/`.

## Kritik dosyalar

Canlı site: her değişiklik kişi onayıyla; `gecis/GERI-DONUS-VE-YEDEKLEME-PLANI.md`.

## Bağlı projeler

yok

## Komutlar

Yerel başlatma yukarıdaki betik; tema paketi `gelistirme/arac/paketle.py`.

## Kurallar

Yedek okuma çıktıları ve giriş bilgileri hiçbir depoya yazılmaz.

## Durum

`gecis/CANLI-GECIS-DURUMU-2026-11-01.md` (geçiş tamamlandı, kalan işler orada).
```

## Onur BukalemunColors (yeni dosya)

```markdown
# Onur BukalemunColors

## Amaç

Sepet ve ödeme olmayan statik katalog sitesi; dönüşüm WhatsApp üzerinden.

## Mimari

`data/*.json` → `build.js` → statik HTML ve site haritası.

## Yığın

Node, sharp; statik HTML, CSS, JavaScript.

## Giriş noktaları

`build.js`.

## Modüller

`data/` içerik, `css/`, `js/`, `scripts/`, `server/`, `admin-panel/`, `test/`.

## Kritik dosyalar

`data/site.json`, `build.js`, `wrangler.jsonc`.

## Bağlı projeler

yok

## Komutlar

`npm run build`, `npm test`, `npm run seo-check`.

## Kurallar

Üretilen HTML elle düzenlenmez; kaynak `data/` ve `build.js`.

## Durum

Kendi `yol-haritasi/` haritası.
```
