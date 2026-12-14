# Uzağa giden özete yeni alan öntanımlı boş

- Tarih: 2026-12-11

## Belirti
[soylendi] ajan terminal çıktısı nabızla herkese açık depoya gidiyordu (S-0190)

## Sebep
[soylendi] yerel panel için eklenen alan nabız özetine kendiliğinden girdi; tek koruma desen maskesiydi

## Çözüm
[soylendi] nabız özetinde alan öntanımlı boşaltılır, yalnız açık ayarla taşınır

## Nasıl yakalanır
[soylendi] yerel() ajan özetine alan eklerken nabiz_ozeti'nin onu uzağa taşıyıp taşımadığını testle sına
