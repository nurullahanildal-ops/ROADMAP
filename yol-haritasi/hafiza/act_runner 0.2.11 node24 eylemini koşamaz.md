# act_runner 0.2.11 node24 eylemini koşamaz

- Tarih: 2026-12-09

## Belirti
Gitea Actions ilk run 13 sn'de düştü; act önbelleğinde actions/checkout action.yml 'using: node24'

## Sebep
checkout@v5 node24 ister; act_runner 0.2.11 (Gitea 1.22 dönemi) node24 tanımaz

## Çözüm
Gitea iş akışında actions/checkout@v4 (node20); test_gitea_ci v5'i yasaklar

## Nasıl yakalanır
Runner yükseltilmeden node24 eylem eklenirse test_gitea_ci.test_checkout_node20 düşer
