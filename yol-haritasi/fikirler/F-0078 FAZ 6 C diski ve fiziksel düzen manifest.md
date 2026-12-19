---
tur: fikir
id: F-0078
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
boyut: L
oncelik: hemen
merdiven: 2
dogrulandi: evet
maddeler: eko-dsk-1, eko-dsk-1a, eko-dsk-1b, eko-dsk-1c, eko-dsk-2, eko-dsk-2a, eko-dsk-3, eko-dsk-3a, eko-dsk-3b, eko-dsk-3c, eko-dsk-3d, eko-dsk-3e, eko-dsk-4, eko-dsk-4a
ilerleme: 14/14
uygulandi: 2026-12-19
---
# F-0078 FAZ 6 C diski ve fiziksel düzen: manifest, hash doğrulamalı onaylı taşıma

## Amaç

Geri alınabilir, hash doğrulamalı, onaylı taşıma ile C:\VAREZ-SIRKET\ düzeni; git geçmişleri ve orijinaller korunur

## Kabul

- Her taşımanın manifesti var (kaynak, hedef, sayı, boyut, sha256 ağaç özeti, git durumu, risk, geri alma).
- Taşıma sonrası hash eşit; proje çalışır ve testi geçer; `git log` ve `git fsck` eşit.
- Geri alma en az bir dalgada denenmiş.
- Eski kaynak yerinde; silme yalnız tek tek kişi onayıyla. Junction / symlink görülünce iş durur.

## Boyut gerekçesi

L: manifest motoru, çalışma merkezi iskeleti, üç taşıma dalgası (küçük depolar, VAREZ, ROADMAP) ve mutlak yol etkisi; her dalga servis durdurma ve yol düzeltme ister.

## İç tarama

- VAREZ R-104: `C:\VAREZ\99-sistem\katalog.db` `tasima(eski, yeni, sha256, boyut, zaman)` tablosu ve `varez.dosya` (katalog.py, kok.py, yasam.py). Manifest bu biçimle uyumlu olur, VAREZ kodu yeniden yazılmaz.
- MOT-DZN `yh tasi` (F-0063): yalnız harita içi madde taşıma; disk taşımasıyla karıştırılmaz.
- F-0072 envanteri: taşıma adayları ve dışlama listesi.
- Kural: otomatik dosya silme yok; Drive / Syncthing ile canlı .git eşitlenmez.

## Dış tarama

Merdiven 2. basamakta durdu: Windows yerleşik `robocopy` (uzun yol, zaman damgası) ve stdlib `hashlib` yetiyor. Dış depo gerekmiyor.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer "taşıma"`, `"manifest"`, `"C diski"`: MOT-DZN (harita içi) bulundu, disk taşıması yok. VAREZ R-104 kaynak olarak anılır.

## Seçilen yol

Stdlib manifest + hash ve Windows yerleşik robocopy; sıra: yedek → doğrula → kopya → hash → yol düzelt → çalıştır → test → git log eşit. Kişi onayı her dalgada.

## Neden hazırı değil

Disk araçları git durumunu, mutlak yol referanslarını (hook, hafıza klasörü, görev zamanlayıcı) ve R-104 kaydını bilmez. Manifest projeye özgü.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-DSK

- 1 Manifest motoru
  - 1a Manifest | sade: kaynak, hedef, proje, dosya sayısı, boyut, sha256 ağaç özeti, git durumu (temiz, itilmemiş), mutlak yol referansları, risk, geri alma; R-104 `tasima` biçimiyle uyumlu | dosyalar: motor/yolharitasi/eko/tasima.py, tests/test_eko_tasima.py
  - 1b Doğrula-kopyala-karşılaştır | sade: yedek → doğrula → robocopy (uzun yol, zaman damgası) → hash → yol düzeltme önerisi; kaynak silinmez; geri alma | sonra: 1a | dosyalar: motor/yolharitasi/eko/tasima.py, tests/test_eko_tasima.py
  - 1c Junction / symlink kapısı | sade: bulunursa durur, kişiye sorar | sonra: 1b | dosyalar: motor/yolharitasi/eko/tasima.py, tests/test_eko_tasima.py
- 2 Çalışma merkezi iskeleti
  - 2a C:\VAREZ-SIRKET\ | sade: boş klasörler (00-YOL-HARITASI, 01-VAREZ-MOTORU, 02-PROJELER, 04-INDEKS, 80-SERVIS) + README + CLAUDE.md (@ içe aktarma); kökte .git yok denetimi; 03 ve 90 README ile R-104 yollarını gösterir, kopya yok | dosyalar: docs/TASARIM.md
- 3 Onaylı taşıma dalgaları | sonra: 1, 2
  - 3a Mutlak yol etkisi | sade: ~/.claude/settings.json hook'ları, ~/.claude/projects/<yol> hafızası, VS Code çalışma alanı, Görev Zamanlayıcı, makineler.toml, [[motor]] kok, Varez CLAUDE.md §11 | dosyalar: yol-haritasi/rapor/
  - 3b Dalga 1 küçük depolar | sade: kişi onayıyla 2–3 küçük depo; manifest → kopya → hash → test → git log eşit; eski yerinde | sonra: 3a | dosyalar: yol-haritasi/rapor/
  - 3c Dalga 2 Varez Şirket → 01-VAREZ-MOTORU | sade: servisler (LM Studio, tray, görevler) durur, taşınır, yollar, test, başlatılır | sonra: 3b | dosyalar: yol-haritasi/rapor/
  - 3d Dalga 3 ROADMAP → 00-YOL-HARITASI\ROADMAP | sade: en son; Claude hafıza klasörü, hook yolları, eklenti, kos görevleri | sonra: 3c | dosyalar: yol-haritasi/rapor/
  - 3e Ortak varlıklar ve referanslar | sade: C:\reference + references + _ORTAK için tek kanonik yer önerisi; orijinal korunur, kopya yok | sonra: 3b | paralel | dosyalar: yol-haritasi/rapor/
- 4 Eski kaynak | sonra: 3
  - 4a Onaylı temizlik listesi | sade: doğrulanmış her kaynak için tek tek kişi onayı; otomatik silme yok | dosyalar: yol-haritasi/rapor/

## Etki

Bütün projelerin fiziksel yeri değişir; en riskli faz. Her dalga ayrı kişi onayı ister; ROADMAP en son taşınır (kos görevleri ve hafıza yolu buna bağlı). Dağılım: manifest motoru laptop, fiziksel taşıma masaüstü.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-1a|EKO-DSK-1a]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-1b|EKO-DSK-1b]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-1c|EKO-DSK-1c]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-1|EKO-DSK-1]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-2a|EKO-DSK-2a]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-2|EKO-DSK-2]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3a|EKO-DSK-3a]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3b|EKO-DSK-3b]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3c|EKO-DSK-3c]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3d|EKO-DSK-3d]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3e|EKO-DSK-3e]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3|EKO-DSK-3]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-4a|EKO-DSK-4a]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-4|EKO-DSK-4]]
<!-- /yh:baglar -->
