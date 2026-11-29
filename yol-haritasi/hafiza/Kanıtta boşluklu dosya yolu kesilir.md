# Kanıtta boşluklu dosya yolu kesilir

- Tarih: 2026-11-29

## Belirti
yh bitti: kanıt dosyası yok: yol-haritasi/kararlar/K-0160 (ad boşlukta kesildi)

## Sebep
kanit.py DOSYA_RE yolu ilk boşlukta bitiriyor; karar / not adları boşluk içerir

## Çözüm
Boşluklu yolu dosya: ile verme; karar için kişi: K-NNNN yaz, ölçüm / test ekle

## Nasıl yakalanır
kanıtta dosya: ardından boşluklu ad
