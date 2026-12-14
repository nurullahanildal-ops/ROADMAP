# Dal birleşmedi engeli: yama ana dalda eşdeğerse sahte

- Tarih: 2026-12-09

## Belirti
[soylendi] S-0088: 'MOT-KOS-119 kodu kendi dalında commit'li ama ana dala birleşmedi' engeli 4 gün açık kaldı, 122 [!] bekledi

## Sebep
[soylendi] yh/is/MOT-KOS-119 dalının yaması ana dala başka commit'lerle eşdeğer girdi; ata ilişkisi (merge-base) olmadığı için teşhis birleşmedi sandı

## Çözüm
[soylendi] Teşhis önce git cherry ana dal ile bakar; '-' (eşdeğer yama) ise engel açılmaz, dal bayat sayılır

## Nasıl yakalanır
[soylendi] git cherry -v main yh/is/<KOD> çıktısında yalnız '-' satırı varsa engel sahte
