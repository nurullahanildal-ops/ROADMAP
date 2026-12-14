# ekip al sina ayrık iş ağacında yanıltıcı KIRIK verir

- Tarih: 2026-12-05

## Belirti
[soylendi] yh ekip al sina birleşik hâlde 3 test düşük der (test_kasa_temiz x2, test_kur güncelle); dal üstünde ve gerçek main'de aynı testler geçer

## Sebep
[soylendi] sina geçici ağacı --detach açar. test_kur kendi klonunu kopyalar; HEAD hiçbir dalın ucunda değilse klon dalsız kalır, git pull düşer. test_kasa_temiz düz main iş ağacında da hata verir (ortam bağımlı)

## Çözüm
[soylendi] Düşüşü ayırmak için aynı testleri düz main iş ağacında ve birleşik ağaçta geçici dalla koş; ikisinde de geçiyorsa dal sağlam. Kalıcı düzeltme yapılmadı: sina geçici ağacı geçici dalda açmalı, kasa_temiz iş ağacında neden düştüğü ayrıca bakılmalı

## Nasıl yakalanır
[soylendi] sina KIRIK derse düşen testleri git worktree add + switch -c ile dal üstünde yeniden koş
