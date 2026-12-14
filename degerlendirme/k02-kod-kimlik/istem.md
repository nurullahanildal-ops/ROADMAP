# Ara kaydı madde koduyla gelince bulunamıyor

`kimlik.py` içindeki `kimlik(maddeler, anahtar)` maddenin kimliğini döndürmeli. Çağıranlar bazen kimliği (`k1`),
bazen madde kodunu (`MOT-KOS-12`) veriyor. Bugün yalnız kimlik tanınıyor.

İstenen:
- Kimlik verilirse o madde.
- Kod verilirse o kodun maddesi; kod büyük/küçük harf ayırmadan eşleşir (`mot-kos-12` de olur).
- Baştaki ve sondaki boşluk yok sayılır.
- Bir değer hem bir maddenin kimliği hem başka maddenin kodu ise kimlik önce gelir.
- Bulunamazsa None.
