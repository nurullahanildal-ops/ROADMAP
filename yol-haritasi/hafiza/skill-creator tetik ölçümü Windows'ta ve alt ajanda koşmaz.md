# skill-creator tetik ölçümü Windows'ta ve alt ajanda koşmaz

- Tarih: 2026-12-04

## Belirti
[soylendi] run_eval.py Windows'ta pipe üstünde select.select ile OSError verir; alt ajanın claude -p çağrısı izin denetimine takılır (ağ + yeni oturum)

## Sebep
[soylendi] Windows select yalnız soket bekler; süreç havuzu yamaları alt sürece taşımaz; kullanıcı düzeyi yh kuruluysa sahte komut gerçekle yarışır; alt ajan sözleşmesi ağı ve ajan başlatmayı yasaklar

## Çözüm
[soylendi] tests/e2e/tetik_olc.py: skill-creator içe alınır, select PeekNamedPipe ile, süreç havuzu iş parçacığına, claude -p --setting-sources project --strict-mcp-config ile geçici projede, ön sınama yh adı görürse durur; ölçümü kişi koşar

## Nasıl yakalanır
[soylendi] tests/test_tetik_eval.py gerçek run_eval'ı sahte claude ile koşar; kişi koşusunda ön sınama
