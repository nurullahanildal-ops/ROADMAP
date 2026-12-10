# Mutlak yol etkisi: taşıma kuru denemesi (EKO-DSK-3a)

Tarih: 2026-12-10. Madde: EKO-DSK-3a. Makine: masaüstü. Araç: `eko/tasima.cikar` (manifest, diske yazmaz; kaynak değişmez).
Ek taranan dosyalar: `~/.claude/settings.json`, `~/.claude.json`, zamanlanmış görevlerin XML dökümü, sürücü `.yolharitasi.toml`.
Referans sayacı 200'de durur (`en az 200`). Plan: [c-diski-duzen-plani.md](c-diski-duzen-plani.md).

| Kaynak | Hedef | Dosya | Boyut | Mutlak yol ref. | Dış ref. | Riskler | Dalga |
|---|---|---|---|---|---|---|---|
| `C:/Projeler/varez-atolye` | `C:\VAREZ-SIRKET\02-PROJELER\varez-atolye` | 29 | 0.0 MB | 0 | — | 1 itilmemiş commit (uzak depo yok) | 3b-1 |
| `C:/Projeler/Varez Robotics` | `C:\VAREZ-SIRKET\02-PROJELER\Varez Robotics` | 1237 | 18.4 MB | 200 | — | 1 itilmemiş commit (uzak depo yok); en az 200 mutlak yol referansı: taşıma sonrası düzeltilmeli | 3b-2 |
| `C:/Projeler/Quest3-Workspace` | `C:\VAREZ-SIRKET\02-PROJELER\Quest3-Workspace` | 1349 | 71.4 MB | 0 | — | 1 itilmemiş commit (uzak depo yok) | 3b-1 |
| `C:/Projeler/VarezVoiceControl` | `C:\VAREZ-SIRKET\02-PROJELER\VarezVoiceControl` | 764 | 151.4 MB | 200 | — | 1 itilmemiş commit (uzak depo yok); en az 200 mutlak yol referansı: taşıma sonrası düzeltilmeli | 3b-2 |
| `C:/Projeler/varez-spatial-interface` | `C:\VAREZ-SIRKET\02-PROJELER\varez-spatial-interface` | 13493 | 437.3 MB | 152 | — | 60 itilmemiş commit (uzak depo yok); 152 mutlak yol referansı: taşıma sonrası düzeltilmeli | 3b-2 |
| `C:/Projeler/VarezEternalcom` | `C:\VAREZ-SIRKET\02-PROJELER\VarezEternalcom` | 235 | 4.0 MB | 16 | ~\.claude.json | 16 mutlak yol referansı: taşıma sonrası düzeltilmeli | 3b-2 |
| `C:/Projeler/Doublepc` | `C:\VAREZ-SIRKET\02-PROJELER\Doublepc` | 450 | 4.6 MB | 18 | ~\.claude.json | 58 commit'lenmemiş değişiklik; 31 itilmemiş commit; 18 mutlak yol referansı: taşıma sonrası düzeltilmeli | 3b-2 |
| `C:/Projeler/Onur BukalemunColors` | `C:\VAREZ-SIRKET\02-PROJELER\Onur BukalemunColors` | 6797 | 215.3 MB | 11 | ~\.claude.json | 26 commit'lenmemiş değişiklik; 11 mutlak yol referansı: taşıma sonrası düzeltilmeli | 3b-2 |
| `C:/Projeler/Varez Modelleme Agent` | `C:\VAREZ-SIRKET\02-PROJELER\Varez Modelleme Agent` | 16042 | 2.2 GB | 200 | — | 53 commit'lenmemiş değişiklik; 1 itilmemiş commit (uzak depo yok); en az 200 mutlak yol referansı: taşıma sonrası düzeltilmeli | 3b-2 |
| `C:/Projeler/Video editör` | `C:\VAREZ-SIRKET\02-PROJELER\Video editör` | 14929 | 463.8 MB | 0 | — | 10 bağlantı (symlink / junction): izlenmedi, taşımadan önce kişiye sorulur | 3b-2 |
| `C:/Projeler/kayseri lojistik web site` | `C:\VAREZ-SIRKET\02-PROJELER\kayseri lojistik web site` | 31255 | 1.5 GB | 112 | — | 2 bağlantı (symlink / junction): izlenmedi, taşımadan önce kişiye sorulur; 112 mutlak yol referansı: taşıma sonrası düzeltilmeli | 3b-2 |
| `C:/FiveM-Dev` | `C:\VAREZ-SIRKET\02-PROJELER\FiveM-Dev` | 31465 | 3.9 GB | 200 | — | 8 bağlantı (symlink / junction): izlenmedi, taşımadan önce kişiye sorulur; 63 commit'lenmemiş değişiklik; 101 itilmemiş commit (uzak depo yok); en az 200 mutlak yol referansı: taşıma sonrası düzeltilmeli | 3b-2 |
| `C:/Projeler/VarezIntercomApp` | `C:\VAREZ-SIRKET\02-PROJELER\VarezIntercomApp` | 162818 | 10.2 GB | 200 | — | 9 bağlantı (symlink / junction): izlenmedi, taşımadan önce kişiye sorulur; 26 commit'lenmemiş değişiklik; 60 itilmemiş commit; bağlı git iş ağacı: mutlak yol tutar, taşıma sonrası `git worktree repair` gerekir; en az 200 mutlak yol referansı: taşıma sonrası düzeltilmeli | 3b-2 |
| `C:/Projeler/Varez Şirket` | `C:\VAREZ-SIRKET\01-VAREZ-MOTORU` | 51124 | 38.3 GB | 200 | — | 2 yol okunamadı: ağaç özeti eksik, taşıma doğrulanamaz; 68 commit'lenmemiş değişiklik; 205 itilmemiş commit; en az 200 mutlak yol referansı: taşıma sonrası düzeltilmeli | 3c |

## Sonuç

- **Dalga 3b-1 (risksiz):** `varez-atolye` ve `Quest3-Workspace`: temiz ağaç, mutlak yol yok, bağlantı yok. Tek risk:
  uzak depo yok (yedek yalnız yerel; kopya `.git`'i de taşır).
- **Dalga 3b-2:** kalanlar önce commit (kirli ağaçlar), sonra mutlak yol düzeltmesi; bağlantı (junction) bulunanlar
  (`Video editör`, `kayseri lojistik web site`, `FiveM-Dev`, `VarezIntercomApp`) kişiye sorulmadan taşınmaz (eko-dsk kuralı).
- `~/.claude.json` üç projeyi (VarezEternalcom, Doublepc, Onur BukalemunColors) mutlak yolla anıyor: taşımadan sonra
  Claude Code proje kaydı yeni yola açılır (eski kayıt kalır, zararsız).
- **3c Varez Şirket:** 38 GB, 68 kirli, 205 itilmemiş commit, 2 okunamayan yol: önce commit + push, servisler durur.
- Hedef boş alanı: en büyük dalga (3c) 38 GB ister; C: 102 GB boş. Silme listesi onaylanırsa ≈ 129 GB.
