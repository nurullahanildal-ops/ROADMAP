# Kapı sorusuna onay cevabı kapıyı açmıyordu

- Tarih: 2026-11-28

## Belirti
[soylendi] Koşu 'hazır madde yok (kapı arkasında)' diyerek duruyor; kişi kapı sorularını onaylamış, sorunlar kapalı, maddeler [ ] ama başlamıyor

## Sebep
[soylendi] suzgec.cevap yalnız karar:: yazıyordu; askiya_al karar'lı maddeyi yeniden sormuyor, sira.kapi ise onay:: arıyor; madde iki kuralın arasında sonsuza dek takılı

## Çözüm
[soylendi] suzgec.kapi_cevabi_uygula: kapı sorusu ekli (KAPI_SORUSU) kişi kararı onaysa maddeye onay:: yazar; cevap sonrasında ve kos.sonraki her madde öncesi çağrılır (eski takılı cevaplar onarılır)

## Nasıl yakalanır
[soylendi] DUR nedeni 'kapı arkasında' iken kararlar/ içinde aynı maddeye Cevap: onay var mı bak; test_suzgec test_kapi_sorusu_* ve test_takili_kapi_cevabi_onarilir
