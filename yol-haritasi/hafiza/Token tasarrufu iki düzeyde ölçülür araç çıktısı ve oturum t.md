# Token tasarrufu iki düzeyde ölçülür: araç çıktısı ve oturum toplamı

- Tarih: 2026-12-09

## Belirti
[soylendi] İkinci projede aynı gün iki gerçek ölçüm: araç çıktısında motorlu 57–66 kat ucuz, taze claude -p oturum toplamında motorlu %1 pahalı (YAY-HER-13)

## Sebep
[soylendi] Kısa taze oturumda toplamı her turdaki sabit bağlam (~50 bin token: sistem istemi, araçlar, kancalar) belirler; motorsuz ajan Grep ile az okur, projenin kendi SessionStart kancası da 'nerede kaldık'ı verir. Bayt/4 tahmini ajanın her şeyi okuyacağını varsayıyordu

## Çözüm
[soylendi] Tasarruf iddiası iki sayıyla ve sınırıyla yazılır (K-0071 iki bölüm); ham sonuç rapor/token-olcum-yay-her-13.json; herkese açık metinde sayı verilmez

## Nasıl yakalanır
[soylendi] Token ölçümünde yalnız araç çıktısı ya da yalnız bayt tahmini varsa: aynı soruyu motorlu/motorsuz taze kopyada claude -p --output-format json ile koş, usage toplamını karşılaştır
