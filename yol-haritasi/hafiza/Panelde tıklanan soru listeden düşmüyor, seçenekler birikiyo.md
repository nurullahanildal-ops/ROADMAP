# Panelde tıklanan soru listeden düşmüyor, seçenekler birikiyor

- Tarih: 2026-11-28

## Belirti
[soylendi] Kişi haritada cevaba tıklıyor, soru Senden beklenen'de kalıyor; aynı soruya dört kez cevap veriyor; altı karışık seçenek çıkıyor

## Sebep
[soylendi] Bekle / Hayır cevabı karar yazıyor ama madde [?] kalıyor, panel [?] her maddeyi bekleyen sayıyordu; yeni soru secenek:: satırlarını ekliyor, eskileri silmiyordu

## Çözüm
[soylendi] Panel son kişi kararı aynı soruyu cevaplıyorsa soruyu Cevapladıkların listesine taşır; yeni soru eski secenek / oneri satırlarını siler; kalıp seçenek reddedilir

## Nasıl yakalanır
[soylendi] Aynı maddeye art arda kişi kararı (olaylar.jsonl cevap ret:true) ya da bir maddede 3'ten çok secenek:: satırı
