# Kişi cevabındaki elle oturum ifadesi tanınmayınca madde ağsız alt ajana gider

- Tarih: 2026-12-10

## Belirti
Elle oturuma izin veriyorum cevabından sonra madde alt ajana veriliyor, her denemede kapanmıyor

## Sebep
elle_oturum_mu kalıp listesinde elle oturum ifadesi yoktu

## Çözüm
sira.py kalıbı eklendi; kos.karar_ana_oturum karar cevabını da elle_oturum_mu ile okur. Yeni cevap şıkkı yazarken test_sira.py'ye örneğini ekle

## Nasıl yakalanır
py -3.12 -m unittest tests.test_sira
