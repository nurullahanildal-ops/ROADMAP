# Laptop salt okunur denetim (EKO-KTL-1a, 2026-12-07)

Yöntem: SSH (`laptop`, 10.77.0.2) üstünden okuma komutları ve `yh makine denetle laptop`. Kurulum yapılmadı, laptopta dosya değiştirilmedi.

## Araçlar ve donanım

| konu | bulunan | durum |
|---|---|---|
| İşletim sistemi | Windows 11 Home 10.0.26300, 64 bit | tamam |
| PowerShell | Windows PowerShell 5.1.26100.9818; `pwsh` (7) yok | 5.1 var |
| Git | 2.45.1.windows.1 | tamam |
| OpenSSH | 9.5p2; `sshd` çalışıyor (otomatik); `ssh-agent` kapalı | tamam |
| Python | 3.14.5 (varsayılan) ve 3.12.10 (`py -0`) | tamam |
| Node | v24.15.0 | tamam |
| Claude Code | 2.1.191, giriş var; masaüstü 2.1.336 | **eski** |
| VS Code | 1.149.0; `anthropic.claude-code@2.1.337`, `yh.yh-harita@0.1.0` | tamam |
| yh skill | `~/.claude/skills/yh` var; sürüm 0.1.0 | tamam |
| İşlemci / RAM | i5-13500H (12 çekirdek / 16 iş parçacığı), 15,7 GB | tamam |
| GPU | RTX 4060 Laptop 8 GB, Intel Iris Xe | tamam |
| Disk | C: 682 GB boş / 952 GB | tamam |

## Gitea erişimi

- `~/.ssh/config`: `Host gitea` → 10.77.0.1:2222, kullanıcı `git`, anahtar `gitea_varez`.
- `git ls-remote gitea:varez/yh-deneme.git HEAD` geçti (`e17223f`). HTTP 3000 ve SSH 2222 açık.
- `varez/ROADMAP`, `varez/roadmap`, `varez/yol-haritasi` laptoptan "Cannot find repository" döndü: ortak depo bu adlarla Gitea'da yok
  (ya hiç açılmadı ya başka adla; depo listesi okunmadı).

## Depo durumu

- Klon: `C:\Projeler\yol-haritasi`, dal `main`, `yh.makine laptop`, `yh.ekip uye`.
- `origin` hâlâ GitHub (`nurullahanildal-ops/ROADMAP`), Gitea değil.
- HEAD `bf38da5b` (2026-12-07 19:29): masaüstü `main`'in atası, 17 commit geride.
- Commit'siz 9 dosya: 7 değişik harita notu (Bitiş, Roadmap, SIMDI, iki alan notu, K-0377, S-0109), 2 yeni karar
  (K-0420, K-0430). Masaüstünde K-0420 / K-0430 numaralı dosya şu an yok.
- `C:\VAREZ-SIRKET\00-YOL-HARITASI\ROADMAP` yok; var olan klon taşınmaz (K-0342).

## Katılımdan önce eksikler (1b kartına girecek)

1. Claude Code güncellenmeli (`claude update`): eski sürümde model takma adı başka modele gidiyor.
2. Ortak depo Gitea'da açılıp itilmeli (ya da gerçek adı karta yazılmalı).
3. Laptop klonundaki 9 commit'siz dosya, uzak değiştirilip çekilmeden önce commit'lenip korunmalı.
4. Klonun uzağı Gitea'ya çevrilmeli.
