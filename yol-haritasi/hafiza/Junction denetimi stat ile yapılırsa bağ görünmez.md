# Junction denetimi stat ile yapılırsa bağ görünmez

- Tarih: 2026-12-11

## Belirti
[soylendi] Junction altındaki dosyalar taranıyor, atlanan listesi boş

## Sebep
[soylendi] stat() bağı izler; st_reparse_tag hedefin değeri olur, is_symlink junction'da False

## Çözüm
[soylendi] lstat al; S_ISLNK ya da st_reparse_tag == IO_REPARSE_TAG_MOUNT_POINT

## Nasıl yakalanır
[soylendi] mklink /J ile gerçek junction kurup tarama sonucunu sına
