# Mock'lanan modül özniteliği tarayıcı korumasını deler

- Tarih: 2026-12-02

## Belirti
[soylendi] Her tam test koşusunda tarayıcıda file:///…/yol-haritasi/x.html sekmesi açılıyor (Dosya bulunamadı); koruma testi yine geçiyor

## Sebep
[soylendi] harita_sayfa.ac varsayılan açıcısı içe aktarma anındaki gerçek webbrowser.open; koruma 'acici in (webbrowser.open, ACICI)' çağrı anında bakıyordu; test webbrowser.open'ı mock'layınca gerçek fonksiyon tanınmadı ve çağrıldı; mock çağrılmadığı için test geçti

## Çözüm
[soylendi] Açıcı varsayılanı None, gerçek açıcı içe aktarma anında yakalanır (_GERCEK) ve tanınır; tests/__init__ en alt katmanı kapatır (webbrowser.get sahte tarayıcı, os.startfile etkisiz); regresyon testi webbrowser.get çağrısını yakalar

## Nasıl yakalanır
[soylendi] Koruma bir nesneyi 'in (modul.f, …)' ile tanıyorsa, varsayılan argümanda aynı nesne var mı ve test modul.f'i mock'luyor mu bak; tarayıcı / dış süreç açan her yolu testte en alt katmandan kapat, yalnız ortam değişkenine güvenme
