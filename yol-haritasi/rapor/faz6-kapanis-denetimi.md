# FAZ 6 kapanış denetimi (EKO-DSK-22)

Tarih: 2026-12-11, masaüstü. Yalnız okundu; geri alma denemesi geçici dizindeki kopyalarda yapıldı. Hiçbir proje,
ayar ya da karantina klasörü değişmedi.

## Sonuç

Taşınan projeler geri alınabilir durumda. Çalışan ayarlarda (görev, kısayol, hizmet, süreç, ortam değişkeni, açılış
kaydı) eski yol yok. Kalan eski yollar kayıt ya da bilerek duran satırlar.

## Karantina ve geri alma

- 12 proje karantinası taşıma manifestiyle dosya dosya (yol, boyut, sha256) karşılaştırıldı: 280 413 dosya, fark 0.
  29 junction manifestteki sayıyla aynı. Eski yerlerin hepsi boş, yani geri alma yolu açık.
- 11 artık karantinası (C: kökü ve `ETERNALCOM`) kendi kaydıyla doğrulandı: fark yok, eski yerler boş.
- Deneme: `varez-atolye` (29 dosya) ve `VarezEternalcom` (235 dosya) karantina kopyaları geçici dizine alındı,
  `karantinadan_geri_al` ile geri alındı; `git fsck` temiz. `out` artığı `artik_geri_al` ile geri alındı.
- Yeni yerdeki 29 junction'ın hepsi çalışıyor.
- `yol-haritasi` ve VAREZ motoru karantinada değil: eski klasörleri duruyor ve HEAD'leri yeni depoda var.

## Eski yol taraması

Bakılan: 204 görev eylemi, 201 kısayol, 35 ortam değişkeni, 20 açılış kaydı, 300 hizmet, 320 süreç, 12 kullanıcı ayar
dosyası, 46 proje ayar dosyası, iki `.claude.json`. Eşleşme görev, kısayol, ortam, açılış, hizmet ve süreçte 0.

| Yer | Ne | Karar |
|---|---|---|
| `ROADMAP/.git/config`, `.yolharitasi.toml` `klon_klasoru`, `makineler.toml` | laptop'un kendi klon yolu | doğru, kalır |
| `.claude/settings.local.json` (ROADMAP, Onur BukalemunColors) | eski komuta verilmiş izin satırı | etkisiz |
| `~/.claude-varez-ikinci/yh-kurulum.json` `ayar_onceki` | kurulum öncesi ayarın yedeği | tarihçe |
| `~/.claude.json` | 12 eski proje kaydı; eski yollu MCP yok | etkisiz |
| `~/.yolharitasi/` `kutu.jsonl`, `yerimleri.jsonl`, `surum.json` | eski kopyaya bağlı kayıtlar | aşağıda |

Eski kopyaya bağlı iki kayıt hâlâ canlı görünüyor:

- Yer imi: oturum açılışında «diğer: yol-haritasi › EKO-DSK-3d (yarım)» eski klasörü gösteriyor.
- Soru kutusu: `Q-0153` (EKO-DSK-27, madde kapalı) eski kökle «bekliyor».

## Öteki ölçütler

- `C:\VAREZ-SIRKET\.git` yok (K-0327).
- 13 depoda (ROADMAP, VAREZ motoru, 11 proje) `git fsck --connectivity-only` temiz; eski yolu gösteren iş ağacı yok.
  `kayseri lojistik web site` ve `Video editör` git deposu değil.
- Görevler `VAREZ Supervisor`, `VAREZ Operator Runner`, `VAREZ R-028 sabah devam`, `yh-ekip-dinle` yeni yolu
  gösteriyor; VAREZ süreçleri yeni yerden çalışıyor.
- `tests/test_eko_tasima.py`: 45/45.
- `C:\Projeler\yol-haritasi` içine taşımadan sonra 08:05'e kadar yazılmış (VS Code git dizini, GitLens, bakım
  önbelleği, 07:31 `pull`). Sonrasında yazma yok, çalışma ağacı temiz, HEAD yeni depoda. 1 zula duruyor.
  VAREZ'in eski klasörüne yazma yok.

## Denetlenmeyenler

- Projelerin kendi testleri / çalıştırmaları bu denetimde koşulmadı (yalnız git bütünlüğü ve junction).
- Laptop'tan masaüstüne eski yolla bağlantı (ağ gerektirir).
- Eski klasörler ve karantina silinmedi: EKO-DSK-18 (2026-12-17, kişi onayı) ve EKO-DSK-4a.
  `C:\Projeler\yol-haritasi` silinmeden önce zulasına bakılmalı.
