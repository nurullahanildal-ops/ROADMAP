# Yedeksiz depoların yedeği (EKO-DSK-20)

Tarih: 2026-12-10. Kişi: "Yedeği al". Uzak: masaüstü Gitea (yalnız LAN), her depoya `gitea` adlı uzak eklendi; `origin`
değişmedi, GitHub'a hiçbir şey itilmedi, force yok.

| Depo | Yer | Gitea | Push | Bundle (`C:\VAREZ_BACKUPS\bundle\2026-12-10\`) |
|---|---|---|---|---|
| varez-sirket | `C:\Projeler\Varez Şirket` | özel, yeni | 43 dal, eşit | 82 MB, verify tamam |
| fivem-dev | `02-PROJELER\FiveM-Dev` | özel, yeni | 1 dal, eşit (LFS hariç) | 74 MB, verify tamam + `fivem-dev-lfs.zip` (56 nesne, sha256 eşit) |
| varez-spatial-interface | `02-PROJELER` | özel, yeni | eşit | 1 MB, verify tamam |
| varez-robotics | `02-PROJELER` | özel, yeni | eşit | verify tamam |
| varez-voice-control | `02-PROJELER` | özel, yeni | eşit | 13 MB, verify tamam |
| quest3-workspace | `02-PROJELER` | özel, yeni | eşit | verify tamam |
| varez-atolye | `02-PROJELER` | özel, yeni | eşit | verify tamam |
| varez-modelleme-agent | `02-PROJELER` | özel, yeni | eşit | 1 MB, verify tamam |
| varez-intercom-app | `02-PROJELER` | özel, yeni | eşit | 184 MB, verify tamam |
| doublepc | `C:\Projeler\Doublepc` (masaüstü kopyası) | özel, yeni | eşit | 1 MB, verify tamam |

"Eşit": her yerel dalın commit'i Gitea'daki dalla aynı (`for-each-ref` karşılaştırması). Kayıt: `bundle\2026-12-10\kayit.json`.

- FiveM-Dev LFS: Gitea'da LFS sunucusu kapalı (`app.ini`'de LFS yok), SSH üzerinden LFS reddedildi. Git geçmişi
  `GIT_LFS_SKIP_PUSH=1` ile itildi; LFS içeriği zip olarak yedekte. Gitea'da LFS'i açmak ayrı madde.
- Kirli ağaçlardaki commit'lenmemiş değişiklik bu yedeğe girmez (yalnız commit'ler). Onlar karantina ve yeni yerde duruyor.
- Bundle'lar aynı diskte; ikinci disk / bulut kopyası yok (Gitea da aynı makinede). Tam güvence için dışarıya bir kopya gerekir.

## Gitea'da LFS açıldı (EKO-DSK-23, 2026-12-10)

- `app.ini`: `[server] LFS_START_SERVER = true`, `[lfs] PATH = …\80-SERVIS\gitea\veri\lfs`; eski hali `app.ini.eko-dsk-23.bak`.
  Gitea görevi (`gitea-baslat`) yeniden başlatıldı.
- FiveM-Dev: `git lfs push --all gitea` 56/56. Sınama: geçici klona `git lfs fetch --all`, 56 nesne, sha256 bozuk 0,
  `git lfs fsck` OK, HEAD eşit (`ac4a3da6`). Yukarıdaki "LFS sunucusu kapalı" notu artık geçerli değil.
