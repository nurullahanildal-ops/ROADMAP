# Canlı depoyu klonlayan test ayrık HEAD'li tam takımda dalsız kalır

- Tarih: 2026-12-08

## Belirti
[soylendi] test_guncelle_kurulumu_kaynaktan_ceker 9 kez yalnız tam takımda düştü, ağaçta geçti; 'commitsiz' sanıldı, hiç düzeltilmedi

## Sebep
[soylendi] tam takım git worktree add --detach ile koşar; sürücü araya commit atınca HEAD'e denk dal kalmaz, git clone dalsız açar, git pull --ff-only 'not on a branch' ile düşer

## Çözüm
[soylendi] MOT-KOS-131f: testte klondan sonra git switch -C main; öldürülen tam takım (0x40010004) kırık değil kesildi sayılır

## Nasıl yakalanır
[soylendi] tam takımda düşüp ağaçta geçen test için ayrık HEAD'li ve ana daldan geride bir worktree'de yeniden koş
