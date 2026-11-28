# Bekle cevabı onay sayıldı, kos kişi maddesini aldı

- Tarih: 2026-11-28

## Belirti
kos kişinin 'ayrı oturumda' dediği yayın maddesini 2 kez alt ajana verdi, kapanmadı, engel sorunu açıldı

## Sebep
onayli() dolu her onay:: değerini onay sayıyordu; 'kişi <tarih>: bekle …' de kapıyı açtı

## Çözüm
onayli() önekten sonra ret/hayır/olmaz/bekle/şimdilik değil ile başlayan cevabı onay saymaz; süzgeç aynı sınıflayıcıyı kullanır
İkinci yarı (S-0032): "ayrı oturumda açık izinle" cevabı genel "Şimdi yap" sorusuyla onaya döndü; artık `oturum:: elle` ya da onay
cevabında ayrı oturum / açık izin varsa kapi(otomatik) onaylı maddeyi de tutar (`kapı: kişi (elle oturum)`); sohbette açılır.

## Nasıl yakalanır
kapı: kişi maddesi kos'ta seçiliyorsa onay:: değerinin cevabına bak; tests/test_elle_oturum.py
