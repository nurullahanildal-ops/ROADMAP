# VAREZ taşınınca sürüm kapısı düşer

- Tarih: 2026-12-10

## Belirti
[soylendi] taşımadan sonra ops start: night ve voice 'release gate unevaluated: the code changed' diye blocked

## Sebep
[soylendi] VAREZ kapı anahtarı config_digest içine evaluation.baseline_dir mutlak yolunu katar; yol değişince anahtar değişir

## Çözüm
[soylendi] yeni yerden varez ops gate koş; OK verince birimler kendiliğinden kalkar

## Nasıl yakalanır
[soylendi] ops status'ta blocked + 'release gate unevaluated'; release.snapshot ile last_gate alanlarını karşılaştır
