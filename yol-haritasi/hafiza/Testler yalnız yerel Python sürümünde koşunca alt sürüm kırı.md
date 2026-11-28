# Testler yalnız yerel Python sürümünde koşunca alt sürüm kırılır

- Tarih: 2026-11-28

## Belirti
py -3.11 ile test_amac ERROR: rmtree() got an unexpected keyword argument 'onexc'; 2000 madde süre testi 2.49 s > 2.0

## Sebep
requires-python >=3.11 ama testler hep py -3.12 ile koşuldu; onexc 3.12+. Süre sınırı tek makinede ölçülüp sabitlendi

## Çözüm
3.12+ API yerine sürümden bağımsız yol (chmod + rmtree). Süre sınırı CI=true iken 3 kat. CI matrisi 3.11 + 3.12

## Nasıl yakalanır
CI'dan önce yerelde: py -3.11 -m unittest discover -s tests -t . ve GIT_CONFIG_GLOBAL=boş dosya CI=true ile koş
