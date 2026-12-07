<!-- yh:uretildi bicim=1 · elle düzenleme: `yh uret` üstüne yazar -->
# Şimdi

yol-haritasi · %90 (987 / 1093 yaprak) · güncellendi 2026-12-07T19:31:28+03:00

▶ **[[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-23|MOT-VRM-23]]** İstek I-0019: hata MOT-VRM-21c için çözüm üret · sırada
  Motor › Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (6. parça) › 23

## Sırada

1. [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-23|MOT-VRM-23]] İstek I-0019: hata MOT-VRM-21c için çözüm üret
2. [[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-10|EKO-GIT-10]] Gitea Actions runner: CI yerelde koşsun
3. [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-21d|MOT-VRM-21d]] Linux: kur_kullanici hesap 'eski' sayımı
4. [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-22|MOT-VRM-22]] Tam takım sonucu geç okununca sahte zaman aşımı
5. [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-19a|MOT-DVR-19a]] Kapanış denetimi
6. [[Düzen — her madde yerli yerinde#^mot-dzn-5c|MOT-DZN-5c]] Gerçek deneme
7. [[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-124|MOT-KOS-124]] Elle oturum kalıbı 'ayrı bir Claude oturumu' cevabını tanısın
8. [[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-126|MOT-KOS-126]] Koşu başvurusu ve makine örneği silinen uzak yuva alanlarını anlatıyor

## Kişi kararı bekliyor

- [[FAZ 1 Ortak Git altyapısı 3 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-20|EKO-GIT-20]] Ayar dosyaya hiç yazılmamıştı (verdiğimiz komutlarda kurulum betiği yoktu). Masaüstünde yönetici PowerShell'de tek komut koş: powershell -ExecutionPolicy Bypass -File C:\Projeler\yol-haritasi\araclar\gitea\kur.ps1 -Kur -YalnizAyar . Sonrasında SSH kullanıcısı git olur: laptopta ~/.ssh/config 'Host gitea' altında User git yazmalı. Sonuç ne?
- [[FAZ 1 Ortak Git altyapısı 3 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-25|EKO-GIT-25]] Masaüstünde yönetici PowerShell'de koş: powershell -ExecutionPolicy Bypass -File C:\Projeler\yol-haritasi\araclar\gitea\dump.ps1 -Kur ; sonra Start-ScheduledTask -TaskName Gitea-Gunluk-Dump (Gitea kısa süre kapanıp açılır). C:\VAREZ_BACKUPS\gitea\dump.log'da TAMAM satırı çıktı mı?
- [[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-119c|MOT-KOS-119c]] MOT-KOS-119c Gerçek ikinci bilgisayarda bir kez denenip uzak testin çalıştığı görülsün: bu iş senin onayını istiyor (elle oturum). Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır); onaylıyor musun?

## Engelli

- [[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-122|MOT-KOS-122]] Uzak tam takım ölçümü: aynı HEAD'de yerel ve laptop süresi · S-0088

## Açık sorunlar

- [[S-0088 yh kos teşhis (bağımlılık) MOT-KOS-119 kodu kendi]] (engel)
- [[S-0109 MOT-KOS-119c Gerçek ikinci bilgisayarda bir kez de]] (karar)

Biten / iptal yaprak: 1005
