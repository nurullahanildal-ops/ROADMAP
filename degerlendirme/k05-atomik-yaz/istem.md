# Not yazılırken hata olunca not yarım kalıyor

`notyaz.py` içindeki `yaz(yol, metin)` notu doğrudan üstüne yazıyor. Yazma yarıda hata verirse (ör. kodlanamayan
karakter) eski not kaybolup yarım dosya kalıyor; Windows'ta satır sonları da CRLF oluyor.

İstenen:
- Yazma atomik olsun: önce aynı klasörde geçici dosyaya yaz, sonra `os.replace` ile yerine koy.
- Hata olursa eski not aynen kalsın, geçici dosya silinsin, hata yukarı geçsin.
- Satır sonları her işletim sisteminde LF (`\n`), kodlama UTF-8.
- Dosya yoksa da çalışsın.
