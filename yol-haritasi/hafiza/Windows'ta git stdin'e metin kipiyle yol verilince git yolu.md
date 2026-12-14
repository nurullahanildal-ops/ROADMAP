# Windows'ta git stdin'e metin kipiyle yol verilince git yolu yok sayar

- Tarih: 2026-11-29

## Belirti
[soylendi] git update-index --index-info 'Ignoring path raf.txt' der, rc 0; stash'in izlenmeyen dosyası yeni dala girmez

## Sebep
[soylendi] subprocess text=True stdin'i Windows'ta yazarken \n'i \r\n yapar; git yolu 'raf.txt\r' okur

## Çözüm
[soylendi] Yol listesi stdin'e -z ile NUL ayraçlı verilir (ls-tree -r -z, update-index -z --index-info); yeni yol için --add

## Nasıl yakalanır
[soylendi] Windows'ta stdin'den yol alan git komutuna (update-index, checkout-index, hash-object --stdin-paths) test: dosya gerçekten indexte mi (ls-files -s)
