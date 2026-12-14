# Bölme turu iki kez kaydedilince sahte 2 deneme sorunu açılıyor

- Tarih: 2026-11-28

## Belirti
[soylendi] Bölme BÖLÜNDÜ dedikten saniyeler sonra aynı madde için kos_deneme ve 'yh kos: 2 deneme kapanmadı' engel sorunu; koşu DUR (S-0034, S-0035)

## Sebep
[soylendi] Bölme paketi işçiye 'yh kos kaydet' dedirtiyordu, sürücü de çıkışta kaydet çağırıyordu; ikinci çağrıda bekleyen kos_bol yok, üst madde açık, deneme sayıldı

## Çözüm
[soylendi] Kaydı yalnız sürücü / yönetici yapar; aynı bölme turunun ikinci kaydı (arada basla yok) yeniden yazılmaz, deneme sayılmaz (MOT-KOS-42)

## Nasıl yakalanır
[soylendi] olaylar.jsonl'de aynı id için kos_kaydet sonuc=bolundu ardından basla olmadan kos_deneme; test_bolme_cift_kaydi_deneme_ve_sorun_acmaz
