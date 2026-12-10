# Uzağa giden özete yeni alan öntanımlı boş

- Tarih: 2026-12-11

## Belirti
ajan terminal çıktısı nabızla herkese açık depoya gidiyordu (S-0190)

## Sebep
yerel panel için eklenen alan nabız özetine kendiliğinden girdi; tek koruma desen maskesiydi

## Çözüm
nabız özetinde alan öntanımlı boşaltılır, yalnız açık ayarla taşınır

## Nasıl yakalanır
yerel() ajan özetine alan eklerken nabiz_ozeti'nin onu uzağa taşıyıp taşımadığını testle sına
