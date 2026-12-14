# Commit'siz kod laptopta sanıldı, masaüstündeki ikinci klondaydı

- Tarih: 2026-12-11

## Belirti
[soylendi] yh kos teşhisi 'kod laptopta 6 dosya, laptop 13:18'den beri sessiz' dedi; laptopta ne dosya ne stash vardı, madde günlerce laptop bekleyecekti (S-0253)

## Sebep
[soylendi] Masaüstünde aynı deponun iki klonu var: C:/Projeler/yol-haritasi ve C:/VAREZ-SIRKET/00-YOL-HARITASI/ROADMAP. Oturum ikinci klonda çalıştı; teşhis 'öteki kopya' = laptop varsaydı

## Çözüm
[soylendi] Kayıp kodu önce bu makinede ara: git worktree list, öteki klonlar (C:/VAREZ-SIRKET altı), scratchpad yama betikleri, oturum kaydında cwd. Bulunca git diff | git apply ile ana klona taşı, sına, commit

## Nasıl yakalanır
[soylendi] Teşhis 'kod öteki makinede' derse: masaüstündeki tüm klonlarda git status ile aynı dosyaları ara; oturum kaydının cd yolu C:/Projeler dışındaysa ikinci klondur
