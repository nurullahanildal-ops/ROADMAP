# Uzun süren otomatik iş paylaşılan ağaçta kirliliği her adımda yeniden denetlemeli

- Tarih: 2026-12-06

## Belirti
[soylendi] ekip oto_al dakikalarca dal sınarken kişi kod yazarsa, sonraki dalın öncesinde bütün kirli dosyalar 'harita notları' iletisiyle commit'lenip itilebilirdi

## Sebep
[soylendi] oto_al ağacın yalnız harita notuyla kirli olduğunu başta bir kez denetliyordu; her dal öncesi commit'te yeniden bakmıyordu. dinle turunda (koşusuz) bu pencere saatlere uzadı

## Çözüm
[soylendi] Her birleşimden önce kirli_yollar + yalniz_harita yeniden; kod kirliyse dur. Tur başına en çok bir dal (en_cok=1), birleşimden önce koşu başladıysa dur (dur=). Ağır tur dinle'den ayrı süreçte (ekip esitle), kilitle

## Nasıl yakalanır
[soylendi] tests/test_ekip_al.py test_sinama_sirasinda_kod_kirlenirse_birlestirmez: sınama çağrısı ağaca kod dosyası yazar, HEAD değişmemeli
