# Ekip panelleri ayrışır: her makine yalnız kendi ağacını sayıyordu

- Tarih: 2026-12-05

## Belirti
[soylendi] Ana makine paneli 905 tamam / Koşu Durdu, laptop paneli 910 tamam / Koşu Canlı MOT-DZN-2b-3; eş paneli çoğu zaman kapalı görünür

## Sebep
[soylendi] harita.json yalnız yerel çalışma ağacından üretiliyordu (ana: main, laptop: kendi yh dalı); koşu hapı yalnız yerel sürücüyü okuyordu; nabız madde taşımıyordu; CEVRIMICI_SN (180) NABIZ_SN'den (600) küçüktü; dinle uzak dalları getirmiyordu

## Çözüm
[soylendi] ekip_gorunum: yerel + origin/ana + birleşmemiş origin/yh dalları birleşimi panel verisine kaplanır (notlara yazılmaz); eş koşusu nabızdan hapa; dinle her tur fetch + değişince harita.json yeniler; görev conhost --headless python ile

## Nasıl yakalanır
[soylendi] tests/test_ekip_gorunum.py: iki klon aynı tamam sayısını verir, eş koşusu hapta görünür, dinle değişimde panel tazeler
