# yh ekle, laptop'un main'e alınmamış dalındaki madde kodunu yeniden verdi

- Tarih: 2026-12-06

## Belirti
[soylendi] yh ekle FAZ 1'e EKO-GIT-9 verdi; EKO-GIT-9 laptop dalında (yh/laptop/eko-git-9) zaten vardı ve kapanmıştı, main'e alınmamıştı

## Sebep
[soylendi] Kod numarası yalnız yerel notlardan sayılıyor; uzak yh/* dallarındaki maddelere bakılmıyor (ekip kipi)

## Çözüm
[soylendi] Elle EKO-GIT-10'a çevrildi. Kalıcı çözüm açık: ekle ekip kipinde git grep 'id:: <onek>-N]' origin/yh/* ile en büyük numarayı da saysın

## Nasıl yakalanır
[soylendi] yh ekle sonrası: for b in $(git branch -r); do git grep -l 'id:: <kod>]' $b; done boş olmalı
