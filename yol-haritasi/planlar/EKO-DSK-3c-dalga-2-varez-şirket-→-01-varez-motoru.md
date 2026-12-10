---
tur: plan
dugum: eko-dsk-3c
tarih: 2026-12-10
---
# EKO-DSK-3c Dalga 2 Varez Şirket → 01-VAREZ-MOTORU

- Madde: [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3c|EKO-DSK-3c]]
- Kabul: VAREZ `C:\VAREZ-SIRKET\01-VAREZ-MOTORU` yerinden çalışır (Supervisor görevi koşar, `python -m varez` testleri geçer),
  git log eşit, eski yol hiçbir ayarda / görevde kalmaz, yedekler `C:\VAREZ_BACKUPS\varez`'de.
- Yöntem kararı (kişi 2026-12-10): **kopya değil, yerinde taşıma** (aynı disk, ad değiştirme). Kopya + yedek 76 GB isterdi;
  ad değiştirme anında ve ek yer istemez. Güvence uzak depo + `git bundle`'dan gelir, yerel ikinci kopyadan değil.

## Ölçülen durum (2026-12-10)

- 38 GB; bunun 32 GB'ı `backups\` (64 günlük zip, silme kuralı yok, günde +1,4 GB). Kod + veri ~4 GB.
- Dal `fix/lms-daemon-job`, 68 kirli dosya, 205 itilmemiş commit (uzak: GitHub `varez.git`), zula yok.
- `.venv` uv ile kurulu (`uv.lock` var); taşınınca betik yolları bozulur, yeniden kurulmalı.
- Zamanlanmış görevler (3): `VAREZ Supervisor` (5 dk'da bir, şu an koşuyor), `VAREZ Operator Runner`, `VAREZ R-028 sabah devam`;
  üçü de `C:\Projeler\Varez Şirket\.venv\Scripts\pythonw.exe` ve mutlak `--home / --config / --data-dir` taşıyor.
- Dış referans: `~/.claude.json` (Claude Code proje kaydı), Claude hafıza klasörü `c--Projeler-Varez--irket`.
- Proje içinde en az 200 mutlak yol referansı (sayaç sınırı); çoğu `runtime\` günlükleri ve belgeler.

## Uygulama planı

Önce (servis açıkken, kesinti yok):
1. Yedek silme listesi kişi onayıyla (ikinci silme listesi S13): son 7 gün + her ayın ilk yedeği kalır (10 zip, 11,6 GB),
   54 zip (22,7 GB) silinir. Taşınacak boyut 38 → ~15 GB.
2. Kirli ağaç: sahibi commit eder ya da `git stash`; ardından `git push origin --all` (force yok) ve
   `git bundle create C:\VAREZ_BACKUPS\varez\varez-2026-12-xx.bundle --all`; bundle `git bundle verify` ile sınanır.
3. Kuru deneme: `tasima.cikar` manifesti (`ek`: görev XML dökümü, `~/.claude.json`) ve referans listesi `REFERANS_SINIRI` kaldırılarak
   tam alınır; düzeltilecek dosyalar ayrılır: `config\*.toml`, betikler (`tools\*.py`, `*.ps1`), `.mcp.json`, `.claude\`.

Kesinti penceresi (kişi hazır olduğunda, ~30 dk):
4. Durdur: `VAREZ Supervisor` görevini devre dışı bırak, `python -m varez ops stop` (yoksa süreçler), LM Studio sunucusu ve tepsi.
   Doğrula: `.venv\Scripts\python*.exe` süreci kalmadı.
5. Taşı: `os.rename("C:\Projeler\Varez Şirket", "C:\VAREZ-SIRKET\01-VAREZ-MOTORU")` (tek adım; açık tanıtıcı varsa başarısız
   olur, kaynağa dokunulmaz). `01-VAREZ-MOTORU` şu an boş olmalı; doluysa dur.
6. Hemen doğrula: ağaç özeti manifestle eşit (`tasima.agac`), `git log --all` eşit (`core.longpaths` gerekirse aç),
   `git status` eşit.
7. `.venv`: sil ve `uv sync --frozen` (önce `--offline` denenir; ağ gerekirse kişiye sorulur).
8. Yol düzelt (3. adımdaki listede yalnız ayar ve betik): `C:\Projeler\Varez Şirket` → `C:\VAREZ-SIRKET\01-VAREZ-MOTORU`.
   Belge ve günlük tarihçe olarak kalır.
9. Yedek yeri: `config\varez.toml`'a `[backup] dir = "C:\\VAREZ_BACKUPS\\varez"`; kalan 10 zip oraya taşınır (aynı disk).
10. Görevler: üç görevin `Execute`, `Arguments`, `WorkingDirectory` alanları yeni yola; `Set-ScheduledTask` ile, XML önce
    `C:\VAREZ_BACKUPS\varez\gorevler-once.xml`'e dökülür.
11. Claude: hafıza klasörü `c--VAREZ-SIRKET-01-VAREZ-MOTORU` adıyla kopyalanır; `~/.claude.json` eski kaydı zararsız kalır.
12. Başlat ve sına: `python -m varez --help`, VAREZ'in kendi test takımı, `ops run` tek tur; Supervisor görevini aç;
    5 dk sonra görev sonucu 0 ve `runtime\` günlüğünde yeni satır.
13. yh: `yol-haritasi/eko/projeler.toml` ve `.yolharitasi.toml` `[[motor]]` kökü yeni yola (varsa).

## Geri dönüş

- 6, 7 ya da 12. adım geçmezse: görevleri `gorevler-once.xml`'den geri yükle, klasörü eski adına geri taşı
  (`os.rename` tersine), `.venv` eski yerde zaten bozulmamıştır (7. adım yalnız yeni yerde yapıldıysa 7'yi eski yerde de yap).
- Bundle ve GitHub kopyası son güvence.

## Riskler

- 205 itilmemiş commit: 2. adım atlanırsa disk hatası geçmişi götürür. 2 tamamlanmadan 4'e geçilmez.
- `uv sync` ağ isteyebilir (paket kurulumu kişiye sorulur, CLAUDE.md sınırı).
- Supervisor `start_lmstudio = true`: durdurulmazsa taşımadan sonra eski yoldan yeniden kalkmaya çalışır.
- Günlük yedek kuralı yoksa sorun tekrarlar: VAREZ'e yedek döndürme (son N gün + aylık) eklenmeli; ayrı madde.
- Kesinti VAREZ sesli asistanını ve operatör koşusunu durdurur; pencereyi kişi seçer.
