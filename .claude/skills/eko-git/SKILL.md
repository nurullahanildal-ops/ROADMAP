---
name: eko-git
description: >
  EKO-GIT- kodlu maddeler için çalışma rehberi. Paket EKO-GIT- ile başlıyorsa
  ya da konu doğrudan Gitea kurulumu / sağlayıcı adaptörü / laptop katılım paketi ise
  kullan. Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü (saglayici.py), GitHub
  push aynası, laptop katılım paketi.
---

# eko-git: LAN Git altyapısı işleri

TASARIM §32 yalnız §32 güncellemesi gerektiren maddelerde okunur:
`grep -n "^## 32\.\|^### 32\." docs/TASARIM.md`, en çok 60 satır `sed -n`.

## 1. Dosya haritası

| Konu | Kod | Test |
|---|---|---|
| Makine kimliği | `motor/yolharitasi/ekip.py` | `test_ekip_sahip.py` |
| Sağlayıcı arayüzü | `motor/yolharitasi/saglayici.py` | `test_saglayici.py` |
| Gitea kurulum betiği | `araclar/gitea/kur.ps1` | `test_gitea_kur.py` |
| Güvenlik duvarı betiği | `araclar/gitea/guvenlik-duvari.ps1` | `test_gitea_duvar.py` |
| Git sağlık denetimi | `motor/yolharitasi/eko/saglik.py` | `test_eko_saglik.py` |
| CLI: `yh eko saglik git` | `motor/yolharitasi/cli.py` | `test_eko_saglik.py` |
| Ekip kipi | `motor/yolharitasi/ekip.py`, `ekip_kos.py` | `test_ekip_kos.py` |
| Laptop katılım denetimi | `kur_kullanici.py`, `motor/yolharitasi/ortam.py` | `test_kur*.py` |
| Katılım devir kartı | `motor/yolharitasi/eko/katilim.py` | `test_eko_katilim.py` |

Büyük dosya bütün okunmaz: `grep -n "^def \|^class "` ile işlevi bul, en çok 60 satır.

## 2. Değişmez kurallar

- **Kuru mod varsayılan.** PS betikleri parametre verilmeden simüle eder; gerçek kurulum `-Kur` ile ve onaylı.
- **Dar kapsam güvenlik duvarı.** Yeni kural: kaynak `10.77.0.2` + yerel/loopback; `Any` kaynak yasak.
- **Force push ve mirror yasak.** `--mirror`, `--force`, uzak dal silme `git push`'ta yok; test varsa `assert`le.
- **Saglayici arayüzünden geç.** Yeni Git çağrısı doğrudan `subprocess` değil; `saglayici.git_calistir`'ı kullan.
- **SHA256 sabit.** `kur.ps1`'de Gitea SHA değiştirilmez (ağ yasak).
- **PS sözdizimi.** PowerShell 5.1: `&&` değil `;`, `C:\...`, `New-Item -ItemType Directory -Force`.

## 3. Madde türüne göre yol

- **Betik işi (`araclar/gitea/`):** `git diff --stat araclar/gitea/` ile başka oturumun değişikliği var mı bak.
  Testler `ParseFile` ile metin denetimi yapar; gerçek PS servis çağrısı yok.
- **Motor işi:** yeni işlevle CLI bağlantısını da düşün; CLI'siz kapanırsa kanıta "CLI yok" yaz, iş aç.
- **TASARIM §32 belgesi:** yalnız §32 bölümüne yaz; önceki alt başlıkların yerini değiştirme.
- **Ekip kipi:** `BILINEN_ALANLAR` değişirse `test_ekip_sahip.py` ve `test_ekip_kos.py` birlikte güncellenir.
- **Katılım işi:** gerçek kurulum kişinin işidir; kanıta "kişi kuracak" yaz; `kisi:: el` madde kişi onayı olmadan kapanmaz.

## 4. Kod yazarken

- Kaynak değişikliği Edit aracıyla; yeni dosyadan önce `git ls-files <yol>`.
- Write aracı CRLF yazabilir: `grep -c $'\r' <yol>` 0 olmalı (depo LF).
- Dokunacağın dosyada başka oturumun commit'siz değişikliği olabilir (`git diff --stat <yol>`).

## 5. Kapanış

`yh bitti <KOD> --kanit "test N/N <dosya> · ruff/mypy temiz"` — `N/N` gerçek sayı; uydurma.
Gerçek kurulum / SSH yapılmadıysa kanıtta "kişi kuracak / kişi uygulayacak" yaz.
