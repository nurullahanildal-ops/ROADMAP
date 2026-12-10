# Junction denetimi stat ile yapılırsa bağ görünmez

- Tarih: 2026-12-11

## Belirti
Junction altındaki dosyalar taranıyor, atlanan listesi boş

## Sebep
stat() bağı izler; st_reparse_tag hedefin değeri olur, is_symlink junction'da False

## Çözüm
lstat al; S_ISLNK ya da st_reparse_tag == IO_REPARSE_TAG_MOUNT_POINT

## Nasıl yakalanır
mklink /J ile gerçek junction kurup tarama sonucunu sına
