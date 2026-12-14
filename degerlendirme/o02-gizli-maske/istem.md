# Hata iletisinde gizli değer sızıyor

`maske.py` içindeki `maskele(metin, gizliler)` günlüğe yazılacak metinden gizli değerleri `***` ile örtüyor.
Eksikler ve hatalar:

1. Boş gizli değer (`""`) verilince metin bozuluyor; boş ve yalnız boşluk değerler yok sayılsın.
2. Gizli değerler iç içe olunca (`abc` ve `abcdef`) uzun olan önce örtülsün; `***def` gibi artık kalmasın.
3. Adresteki kullanıcı bilgisi örtülsün: `https://ali:s3cr3t@host/yol` → `https://***@host/yol`.
4. `Authorization: Bearer xyz` ve `Authorization: Basic xyz` başlığının değeri örtülsün → `Authorization: Bearer ***`.
5. Sorgu parametresi değeri örtülsün: adı (büyük/küçük harf ayırmadan) `key`, `api_key`, `apikey`, `token`,
   `access_token`, `secret`, `password` olan `?ad=değer` / `&ad=değer` → `?ad=***`. Öteki parametreler kalır.

Maskelenmiş metin bir kez daha maskelenirse değişmesin.
