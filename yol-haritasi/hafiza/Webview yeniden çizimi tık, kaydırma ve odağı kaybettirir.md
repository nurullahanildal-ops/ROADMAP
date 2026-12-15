# Webview yeniden çizimi tık, kaydırma ve odağı kaybettirir

- Tarih: 2026-12-04

## Belirti
[soylendi] Kenar kokpitte ve canlı bantta tık bazen boşa düşüyor; harita yenilenince panel içi kaydırma başa dönüyor, arama kutusuna yazarken odak gidiyor; Ayrıntı içeriği kayboluyor

## Sebep
[soylendi] Kenar her ajan adımında webview.html'i baştan yüklüyordu; canlı bant 5 sn'de bir ve her veri iletisinde #kok innerHTML'i tümden yeniden kuruluyordu; tık işleyicisi e.target'ın sınıfına bakıyordu (düğme içindeki <b>'ye tık kaçıyordu)

## Çözüm
[soylendi] İlk çizimden sonra postMessage ile yalnız gövde; aynı veri/bant HTML'i gelirse çizme; yeniden çizimde iç kaydırma ve odağı anahtarla al-koy; Ayrıntı'yı yeniden çizen işlevi sakla; tıkta closest('button, a, …') kullan; panel retainContextWhenHidden

## Nasıl yakalanır
[soylendi] Panel değişikliğinde başsız tarayıcıda (Playwright) iletiyle yeniden çizim sonrası scrollLeft/scrollTop ve document.activeElement karşılaştır
