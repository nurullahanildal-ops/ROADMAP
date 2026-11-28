# Açık stdin denemesi communicate ile yapılmaz

- Tarih: 2026-11-28

## Belirti
input bekleyen test, stdin=PIPE ile çalıştırınca geçti; terminalde takılıyordu

## Sebep
Popen.communicate() girdi yoksa stdin'i hemen kapatır; input EOFError alır, bekleme görünmez

## Çözüm
stdin=PIPE açık bırak, stdout dosyaya, p.wait(timeout) kullan; önce eski sürümün takıldığını göster

## Nasıl yakalanır
takılma düzeltmesinde eski kod aynı koşulda takılmıyorsa deneme yanlış
