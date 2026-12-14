# GitHub Actions kotası doldu, CI haftalarca kırmızı kaldı fark edilmedi

- Tarih: 2026-12-06

## Belirti
[soylendi] 2026-12-05'ten beri her run 1-2 sn'de failure, adım yok; ondan önce de 29 Kasım'dan beri tek yeşil run yok (78 run)

## Sebep
[soylendi] Özel depoda 2000 dk/ay; matrix 4 iş (2 Windows = 2x dakika), her dal push + PR çift tetik, main'de cancel-in-progress her push'ta yarım run'ı iptal edip dakikayı boşa yakıyordu; takım 17-20 dk, timeout 20 dk sınırda. Kimse gh run list'e bakmıyordu

## Çözüm
[soylendi] Depo açık yapıldı (K-0337, dakika ücretsiz); CI yalnız main push + PR + elle; main'de iptal yok; timeout 30; checkout@v5/setup-python@v6; uzun vade EKO-GIT-10 Gitea runner

## Nasıl yakalanır
[soylendi] gh run list -L 5: iş adımı 0 ise kota/fatura; annotation 'recent account payments have failed or your spending limit'. Yeşil run yoksa sor
