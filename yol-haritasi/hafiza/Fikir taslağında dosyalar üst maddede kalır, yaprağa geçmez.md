# Fikir taslağında dosyalar üst maddede kalır, yaprağa geçmez

- Tarih: 2026-12-05

## Belirti
yh fikir yerlestir sonrası yapraklar için 'dosya listesi yok, tahmin de çıkmadı' uyarısı; dal hızlanması 1.00×

## Sebep
taslak satırındaki '| dosyalar:' yalnız o satırın maddesine yazılır; koşu ve dal genişliği yaprağın kendi dosyalar:: alanını okur

## Çözüm
dosyalar: eki alt maddelere (yapraklara) yazılır; yerleşmiş yapraklar için yh ayarla <id> dosyalar '<yol, yol>'

## Nasıl yakalanır
yerlestir çıktısında 'dosya listesi yok' satırı; kartta dosyalar: yalnız üst satırda
