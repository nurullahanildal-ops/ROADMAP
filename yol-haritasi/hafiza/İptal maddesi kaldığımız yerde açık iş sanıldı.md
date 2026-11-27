# İptal maddesi kaldığımız yerde açık iş sanıldı

- Tarih: 2026-11-27

## Belirti
Oturum açılışı 'Son iş: X — KAPANMADI, Sıradaki adım: X' dedi; X [-] iptaldi

## Sebep
kaldigimiz_yer kapanmayı yalnız etkin [x] + kanıt ile ölçüyordu; [-] (BITMIS) kapanmamış sayıldı

## Çözüm
beyin.kapandi_mi: [-] kapanmış; etiket İPTAL, sıradaki imleçten gelir. Pano (haritaveri) aynı yardımcıyı kullanır

## Nasıl yakalanır
tests/test_haritaveri.py IptalTesti: basla + iptal sonrası kaldigimiz_yer İPTAL der, sıradaki adım iptal maddesi değil
