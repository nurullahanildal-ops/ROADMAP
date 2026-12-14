# Paylasilan not yerinde yazilinca paralel okuyucu yarim dosya gorur

- Tarih: 2026-12-13

## Belirti
[soylendi] CI Windows'ta arada 'madde yok: BE-YUV-2' (test_surucu_ozet_yazar); yerelde tek koşuda geçer

## Sebep
[soylendi] bicim.not_yaz write_text ile önce dosyayı boşaltıp sonra yazıyordu; paralel yuvada işçi notu yazarken sürücü Harita.yukle ile aynı notu okuyup boş/yarım içerik gördü

## Çözüm
[soylendi] Geçici dosyaya yaz + os.replace; Windows'ta yer değiştirme anındaki PermissionError okuyucuda (metin_oku) ve yazıcıda kısa arayla yeniden dene

## Nasıl yakalanır
[soylendi] Bir yazıcı ve bir okuyucu iş parçacığıyla 1 sn stres testi (tests/test_not_yaz_atomik.py): okuyucu tam satır sayısını görmeli, hata almamalı
