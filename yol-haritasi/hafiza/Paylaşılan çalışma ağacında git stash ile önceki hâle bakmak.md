# Paylaşılan çalışma ağacında git stash ile önceki hâle bakmak başka işi siler

- Tarih: 2026-11-28

## Belirti
[soylendi] Koşudan sonra haritada biten maddeler, kod ve olay kayıtları yok; çalışma ağacı saatler önceki hâlde; git stash list'te eski bir stash duruyor

## Sebep
[soylendi] İşçi 'test önceden de kırık mı' diye git stash + test + pop yaptı; pop çakıştı (testin ürettiği PNG ya da yeni dosya), kurtarmak için git checkout stash@{0} -- . ile yanlış (eski) stash'i bütün dosyaların üstüne yazdı. Aynı ağaçta başka oturumların commit'lenmemiş işi vardı

## Çözüm
[soylendi] Kayıp stash commit'i bul (git fsck --lost-found / oturum dökümünde 'Dropped' ya da git stash satırı); yalnız git nesneleriyle üç yollu birleştir: taban = yanlış yazılan ağaç, şimdi = sonrası, kayıp = stash commit'i (git commit-tree + merge-tree --write-tree); sona eklemelerde iki taraf, durum çakışmasında kayıp taraf; önce refs/yh-kurtarma/* yedek ref'leri, sonra git restore --source --worktree; hemen commit

## Nasıl yakalanır
[soylendi] Oturum başı kaldığımız yer maddesi haritada yok; yh dogrula 'bilinmeyen bağımlılık'; olay günlüğünde saatlerce boşluk; git stash list boş değil
