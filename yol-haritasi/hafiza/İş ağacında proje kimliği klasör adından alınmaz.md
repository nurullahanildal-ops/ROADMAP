# İş ağacında proje kimliği klasör adından alınmaz

- Tarih: 2026-12-02

## Belirti
[soylendi] Ayrı git worktree'de tam test: 7 test düşer (gizlilik, bekçi, kanıt 'terim' reddi); ana ağaçta temiz

## Sebep
[soylendi] gizlilik/islem kendi adı kok.name ya da motorun üst klasör adından alıyordu; iş ağacında ad madde kodu, depo adı öteki proje sayıldı

## Çözüm
[soylendi] gizlilik.ana_kok: git-common-dir'in üstü; kendi ad kümesine ana kök adı eklenir

## Nasıl yakalanır
[soylendi] Kimliği klasör adından okuyan kod; testi 3 worktree'de aynı anda koş (adları depo adından farklı)
