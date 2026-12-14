# Açık stdin denemesi communicate ile yapılmaz

- Tarih: 2026-11-28

## Belirti
[soylendi] input bekleyen test, stdin=PIPE ile çalıştırınca geçti; terminalde takılıyordu

## Sebep
[soylendi] Popen.communicate() girdi yoksa stdin'i hemen kapatır; input EOFError alır, bekleme görünmez

## Çözüm
[soylendi] stdin=PIPE açık bırak, stdout dosyaya, p.wait(timeout) kullan; önce eski sürümün takıldığını göster

## Nasıl yakalanır
[soylendi] takılma düzeltmesinde eski kod aynı koşulda takılmıyorsa deneme yanlış
