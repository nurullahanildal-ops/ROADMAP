# Skill açıklaması modül adı yerine paket kodu üzerinden tetiklenmeli

- Tarih: 2026-12-08

## Belirti
[soylendi] Skill token ortalaması skill'siz işlerin 5× üstünde çıktı (S-0140); description modül adı içerdiğinden başka skill paketlerinde de tetikleniyordu

## Sebep
[soylendi] Modül adı (beyin, devir, fikir, yerimi) geniş eşleşiyor; paket kodu (MOT-BEY-) spesifik

## Çözüm
[soylendi] description yalnız paket kodu kalıbını aç; CLAUDE.md'de zaten geçen kuralları SKILL.md'den kaldır

## Nasıl yakalanır
[soylendi] Skill sağlık denetimi token ortalaması 2× eşiği aştığında hemen tetiklenmeli
