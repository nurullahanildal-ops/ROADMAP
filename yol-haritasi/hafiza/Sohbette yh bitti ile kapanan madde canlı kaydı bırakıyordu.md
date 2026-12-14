# Sohbette yh bitti ile kapanan madde canlı kaydı bırakıyordu

- Tarih: 2026-11-28

## Belirti
[soylendi] Yeni sohbette Edit / Write kancası 'X başka sohbette sürüyor' diye reddetti; X zaten [x]

## Sebep
[soylendi] kos_canli.json maddesini yalnız kos kaydet temizliyor; önceki sohbet maddeyi yh bitti ile kapatıp kaydet demeden bitti, kayıt oturum_sn (1 saat) boyunca taze kaldı

## Çözüm
[soylendi] yh bitti kayıttaki madde kendisiyse kapandi işareti koyar; yazma kancası ve baska_zincir kapanmış maddeyi atlar; kayıt silinmez çünkü kaydet ölçümü baslangic'ı okur

## Nasıl yakalanır
[soylendi] kos durum 'canlı kayıt · madde X' derken yh goster X [x] gösteriyorsa kayıt bayattır
