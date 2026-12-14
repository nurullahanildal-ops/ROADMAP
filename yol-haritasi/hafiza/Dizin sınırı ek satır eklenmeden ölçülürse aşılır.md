# Dizin sınırı ek satır eklenmeden ölçülürse aşılır

- Tarih: 2026-12-11

## Belirti
[soylendi] hafiza/00_INDEX.md 18 488 bayt, sınır 18 432; test_depo_dizini_sinirda kırık, arşivleyici tetiklenmedi

## Sebep
[soylendi] indeks_yaz boyutu arşiv notu çıkarılmış hâlde ölçüp notu sonra ekliyordu; her yazımda bir boş satır da birikiyordu

## Çözüm
[soylendi] Boyutu yazılacak son hâliyle (not yerinde) ölç; baştaki boş satırları kırp

## Nasıl yakalanır
[soylendi] Sınır denetimi yapan her yazıcıda ölçülen liste ile yazılan liste aynı mı bak; tekrar yazmada büyüme testi
