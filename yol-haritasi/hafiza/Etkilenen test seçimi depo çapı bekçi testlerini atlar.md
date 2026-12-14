# Etkilenen test seçimi depo çapı bekçi testlerini atlar

- Tarih: 2026-12-09

## Belirti
[soylendi] ekip al sina etkilenen kipinde dal geçti alıyor, bütün depoyu tarayan test birleşik ağaçta düşecek

## Sebep
[soylendi] seçim değişen dosyaya import bağıyla yapılıyor; klasör tarayan test hiçbir dosyaya bağlı görünmüyor

## Çözüm
[soylendi] yapılandırmadaki ekip her_zaman listesi seçime eklenir; yeni bekçi testi yazılınca listeye konur

## Nasıl yakalanır
[soylendi] tests altında rglob / glob ile depo tarayan test listede mi diye bak
