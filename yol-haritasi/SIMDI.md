<!-- yh:uretildi bicim=1 · elle düzenleme: `yh uret` üstüne yazar -->
# Şimdi

yol-haritasi · %90 (975 / 1083 yaprak) · güncellendi 2026-12-07T17:30:31+03:00

▶ **[[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-10|EKO-GIT-10]]** Gitea Actions runner: CI yerelde koşsun · sırada
  Ekosistem › FAZ 1 Ortak Git altyapısı (2. parça) › 10

## Sırada

1. [[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-10|EKO-GIT-10]] Gitea Actions runner: CI yerelde koşsun
2. [[Başlangıç hattı 20 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-161|MOT-BAS-161]] Uzak istem sınırı örnek testte 26 bayt payla geçiyor
3. [[Düzen — her madde yerli yerinde#^mot-dzn-4a|MOT-DZN-4a]] Yeni maddede yer ve sıra denetimi
4. [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-21c|MOT-VRM-21c]] Linux: tam takım alt süreci ve Windows'a bağlı kod
5. [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-21d|MOT-VRM-21d]] Linux: kur_kullanici hesap 'eski' sayımı
6. [[Düzen — her madde yerli yerinde#^mot-dzn-2c|MOT-DZN-2c]] Motor ekleme ön koşulu
7. [[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-119c|MOT-KOS-119c]] Gerçek laptopta tek uzak tam takım denemesi (ana oturum, ssh)
8. [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-19a|MOT-DVR-19a]] Kapanış denetimi
9. [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-5b|MOT-EKP-5b]] Harita ve belge
10. [[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-123|MOT-KOS-123]] Uzak yuva testleri tam takım yükünde kararsız: 3 test düşüyor, tek başına 13/13

## Kişi kararı bekliyor

- [[FAZ 1 Ortak Git altyapısı 3 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-20|EKO-GIT-20]] Laptop Gitea'ya SSH ile bağlanıp klonladı; yalnız yeni ayar (kullanıcı git, adres 10.77.0.1) çalışan Gitea'ya yüklenmemiş ve bu oturum yönetici değil. Masaüstünde yönetici PowerShell aç, sırayla koş: Stop-Process -Name gitea -Force ; Start-ScheduledTask gitea-baslat ; powershell -ExecutionPolicy Bypass -File C:\Projeler\yol-haritasi\araclar\gitea\dump.ps1 -Kur ; Start-ScheduledTask Gitea-Gunluk-Dump (son ikisi EKO-GIT-19 yedek görevi). Gerisini koşu dener. Yaptın mı?

## Engelli

- [[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-122|MOT-KOS-122]] Uzak tam takım ölçümü: aynı HEAD'de yerel ve laptop süresi · S-0088

## Açık sorunlar

- [[S-0088 yh kos teşhis (bağımlılık) MOT-KOS-119 kodu kendi]] (engel)

Biten / iptal yaprak: 991
