---
tur: karar
id: K-0164
kapsam: madde
kaynak: kisi
tarih: 2026-11-30
dugum: MOT-BAS-46
konu: sorgu
---
# K-0164 İki KRİTİK motor bulgusu ve K-0102 kararının başlığı ('tek komutla başlatan akış yok') artık doğru değil. cli.py'de `yh yarim --hepsi` var (MOT-BAS-46 maddesi). Karar başlığı hâlâ eksikliği anlatıyor, bu da sorgu paketini eskimiş bir KRİTİK ile şişiriyor ve kod kapısını gereksiz yere kapalı tutabilir.?

- Soru: İki KRİTİK motor bulgusu ve K-0102 kararının başlığı ('tek komutla başlatan akış yok') artık doğru değil. cli.py'de `yh yarim --hepsi` var (MOT-BAS-46 maddesi). Karar başlığı hâlâ eksikliği anlatıyor, bu da sorgu paketini eskimiş bir KRİTİK ile şişiriyor ve kod kapısını gereksiz yere kapalı tutabilir.?
- Cevap: K-0102'ye 'çözüldü: MOT-BAS-46, --hepsi' notu düşün. cli.py:110'a bağlı iki KRİTİK bulguyu kapatın. Motor taraması bulguyu yeniden üretmeden önce kodda --hepsi var mı diye baksın.
