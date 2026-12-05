---
tur: fikir
id: F-0066
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
merdiven: 1
boyut: M
dogrulandi: evet
maddeler: ekl-kur-7, ekl-kur-7a, ekl-kur-7b, ekl-kur-8, ekl-kur-8a, ekl-kur-9, ekl-kur-9a, ekl-kur-9b
ilerleme: 8/8
uygulandi: 2026-12-05
---
# F-0066 Sürüm kontrolü ve tek komutla güncelleme (yh surum / yh guncelle)

## Amaç

Herhangi bir projede yh motor, kullanıcı skill/komutları ve VS Code eklentisinin GitHub'daki sürüme göre güncel olup olmadığını tek komutla ve oturum başında günde bir görür; yh guncelle ile günceller

## Kabul

- Herhangi bir projede `yh surum`: motor sürümü (`__version__` + kısa sha + commit tarihi), depo `origin/main`'e göre önde / geride, kullanıcı skill/komutları (yh-kurulum.json + içerik farkı), VS Code eklentisi (kaynak.json özeti) için "güncel" ya da "eski: ne yapmalı" satırı; `--json`.
- Ağ yalnız günde bir `git ls-remote` (5 sn zaman aşımı, önbellek `~/.yolharitasi/surum.json`); ağ yoksa sessiz, yerel katmanlar yine denetlenir.
- `yh guncelle`: `git pull --ff-only` (yerel değişiklik ya da ayrık dal varsa durur, söyler) + `kur_kullanici --guncelle` + `kur --vsix`; her adımın sonucu yazılır.
- SessionStart kancası: eskiyse tek satır "yh eski (N commit geride): yh guncelle".
- Eklenti durum çubuğu ve paneli aynı `yh surum --json` verisini gösterir; Güncelle düğmesi `yh guncelle` çalıştırır.

## Boyut gerekçesi

M: yeni modül surum.py + cli + kanca + eklenti; parçalar (eskiMi, surum_bicim, kur --vsix) var.

## İç tarama

- `eskiMi` (eklenti/yh-harita/extension.js:51): kurulu eklentiyi yalnız yerel depo özetiyle karşılaştırır; depo GitHub'dan eskiyse fark etmez.
- `kur_kullanici.surum_bicim` (kur_kullanici.py:58) ve `~/.claude/yh-kurulum.json`: skill/komut sürümü kaydı var; karşılaştırma yalnız kurulumda.
- `__version__ = "0.1.0"` hiç artmamış (motor/yolharitasi/__init__.py); sürüm yerine git sha karşılaştırılmalı.
- `yh --surum` bayrağı yalnız sabit metin basar (cli.py:36).
- `kur_git.git_durumu` (motor/yolharitasi/kur_git.py) önde/geride hesabını ağsız yapıyor: yeniden kullanılır.
- Uzak: `origin https://github.com/nurullahanildal-ops/ROADMAP.git`.

## Dış tarama

Dış depo gerekmez: iç kodda kökü ve hazır parçalar var (iç tarama). Ağ taraması yapılmadı.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- yh sor benzer: 'eklenti sürüm kontrolü güncel mi' → yok; kod: grep surum/version/eskiMi, kur_kullanici.surum_bicim, kaynak.json

## Seçilen yol

kendimiz: surum.py tek doğruluk kaynağı; kanca ve eklenti onu çağırır (K-0300: günde bir ağ).

## Neden hazırı değil

VS Code pazar yeri güncellemesi yok (vsix elle); skill/komut kurulumu yh'ye özgü.

## Lisans

Kod alınmıyor.

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · ek: `| sade: …` `| dosyalar: a.py, b/` `| sonra: 1a` `| paralel` (alt maddeler varsayılan sıralı; dallar şerittir) -->

alan: EKL-KUR

- 1 `yh surum` | dosyalar: motor/yolharitasi/surum.py, motor/yolharitasi/cli.py, tests/test_surum.py
  - 1a Yerel katmanlar | sade: motor sha + tarih, kullanıcı skill/komut dosyalarının depoyla içerik farkı, eklenti kaynak.json özeti; `--json`; ağ yok
  - 1b Uzak karşılaştırma | sade: günde bir `git ls-remote origin main` (5 sn, önbellek `~/.yolharitasi/surum.json`); önde / geride sayısı yerel izleme dalından; ağ yoksa sessiz | sonra: 1a
- 2 `yh guncelle` | sonra: 1 | dosyalar: motor/yolharitasi/surum.py, motor/yolharitasi/cli.py, tests/test_guncelle.py
  - 2a Güncelle | sade: `git pull --ff-only` (kirli ağaç ya da ayrık dal: durur, nedenini yazar) → `kur_kullanici --guncelle` → `kur --vsix`; adım başına sonuç; sonra `yh surum`
- 3 Her projede uyarı | sonra: 1 | dosyalar: motor/yolharitasi/kanca.py, eklenti/yh-harita/extension.js, tests/test_surum_kanca.py, tests/test_eklenti_surum.py
  - 3a SessionStart satırı | sade: önbellekten (gerekirse arka planda yenileyerek) eskiyse tek satır; güncelse hiçbir şey
  - 3b Eklenti | sade: `eskiMi` yerine `yh surum --json`; durum çubuğu "⚠ yh eski", Güncelle düğmesi `yh guncelle`; başka projede de çalışır | sonra: 3a

## Etki

Kişi hangi projede olursa olsun eski motor / skill / eklentiyle çalıştığını hemen görür ve tek komutla günceller.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-7a|EKL-KUR-7a]], [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-7b|EKL-KUR-7b]], [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-7|EKL-KUR-7]], [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-8a|EKL-KUR-8a]], [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-8|EKL-KUR-8]], [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-9a|EKL-KUR-9a]], [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-9b|EKL-KUR-9b]], [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-9|EKL-KUR-9]]
<!-- /yh:baglar -->
