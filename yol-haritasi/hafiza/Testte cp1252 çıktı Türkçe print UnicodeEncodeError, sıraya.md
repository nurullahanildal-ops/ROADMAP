# Testte cp1252 çıktı: Türkçe print UnicodeEncodeError, sıraya bağlı kırmızı

- Tarih: 2026-12-06

## Belirti
[soylendi] GitHub Windows koşucusunda (cp1252) kur_kullanici testleri UnicodeEncodeError 'charmap' ... '\u0131'; yerel Türkçe Windows (cp1254) geçiyor; hangi testin önce cli.main çağırdığına göre değişiyor

## Sebep
[soylendi] stdout'u UTF-8 yapan yalnız cli.main; testler işlevleri doğrudan çağırınca atlanıyor. kur_kullanici.main hiç yapmıyordu

## Çözüm
[soylendi] kur_kullanici.main ve tests/__init__.py stdout/stderr reconfigure(encoding='utf-8')

## Nasıl yakalanır
[soylendi] PYTHONIOENCODING=cp1252 py -3.11 -m unittest discover -s tests -t . ; yeni giriş noktası ekleyince UTF-8 reconfigure şart
