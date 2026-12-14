# Projeler arası taşıma fikir bağlı maddede geri alınıyor

- Tarih: 2026-12-07

## Belirti
[soylendi] Düzen gerçek denemesi (MOT-DZN-5c, 2026-12-07, haritanın ve yh-ornek'in geçici kopyasında): yh tasi EKO-CKR-2 --hedef yh-ornek:BE-CEK 'taşıma geri alındı, kopuk bağ: kaynak:: [[F-0075 …]] hedefi yok'; --bagli kir de aynı; --sim hatayı söylemedi. Geri alma temiz. Çalışanlar: aynı projede taşıma (2 madde, dogrula 0 hata), kaynak satırı silinince projeler arası taşıma (3 madde, bağ ikinci:, geldigi::, dogrula 0 hata), sorgula duzen --tum (69 bulgu: 68 sıra, 1 yer), sirala cevabı 2 kez uygulandı. havuz ve tasi cevabı denenmedi

## Sebep
[soylendi] kaynak:: bağı taşınan satırla hedefe aynen gidiyor, fikir notu hedef kasada yok; sim hedefte dogrula koşmuyor. Birim testindeki maddelerde fikir bağı yok

## Çözüm
[soylendi] Düzeltildi (MOT-DZN-8): kaynak bağı hedefte `ikinci:yol-haritasi:F-…` biçimine çevriliyor, --sim aynı satırı söylüyor. Gerçek deneme (2026-12-07, K-0387): fikir bağlı deneme maddesi MOT-DZN-9, yh-ornek BE-CEK-2'ye taşındı; iki projede dogrula 0 hata, kaynakta yönlendirme satırı, hedefte geldigi::. yh-ornek motor listesine yalnız taşıma süresince eklendi, sonra ayar eski haline döndü

## Nasıl yakalanır
[soylendi] Taşıma testinde kaynak:: [[F-…]] taşıyan madde kullan; yeni özelliği gerçek haritanın kopyasında dene (USERPROFILE ve [[motor]] geçici klasöre)
