# Python 3.11 argparse: '?'/'*' konumlu seçenekten sonra gelirse unrecognized

- Tarih: 2026-12-06

## Belirti
[soylendi] 3.11'de 'yh kos plan --serit UI-1' ve 'yh uzak m --ad x -- komut' SystemExit 2 (unrecognized arguments); 3.12'de çalışıyor. Yerel tek sürüm 3.12 olduğundan görünmedi

## Sebep
[soylendi] 3.11 argparse nargs='?'/'*' konumluyu seçeneklerden önce boş eşler, sonraki değer fazla sayılır; 3.12 düzeltti

## Çözüm
[soylendi] cli._ayristir: parse_known_args + kos id / uzak '--' kalanını yerine koy, başka fazla argümanda yine hata. Test: test_uzak_105e

## Nasıl yakalanır
[soylendi] py -3.11 ile tam takım (CI matrix 3.11); yeni konumlu nargs='?' eklerken 'komut --secenek DEGER' biçimini 3.11'de sına
