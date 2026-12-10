# VAREZ taşınınca sürüm kapısı düşer

- Tarih: 2026-12-10

## Belirti
taşımadan sonra ops start: night ve voice 'release gate unevaluated: the code changed' diye blocked

## Sebep
VAREZ kapı anahtarı config_digest içine evaluation.baseline_dir mutlak yolunu katar; yol değişince anahtar değişir

## Çözüm
yeni yerden varez ops gate koş; OK verince birimler kendiliğinden kalkar

## Nasıl yakalanır
ops status'ta blocked + 'release gate unevaluated'; release.snapshot ile last_gate alanlarını karşılaştır
