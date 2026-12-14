# Not birleşim sürücüsü tekrar eden anahtarda laptop dalını kilitliyordu

- Tarih: 2026-12-10

## Belirti
[soylendi] oto_al laptop dalını (yh/laptop/mot-kos-143) 'FAZ 6 C diski ... 3.md' notunda çakışma ile reddetti; iki makine de bekledi

## Sebep
[soylendi] _anahtar_haritasi aynı anahtarı (secenek::) ikinci kez görünce ilkini eziyordu, birim değişmiş sayılıp Cakisma doğuyordu; ayrıca iki makinenin aynı maddeye ayrı yazısında taraf tercihi yoktu, laptop hazirla.baslangic ile masaüstü notlarına oncelik:: yazıyordu

## Çözüm
[soylendi] Çok değerli anahtar satırları birleştirilir; ekip birleşiminde YH_BIRLESIM_ANA/YH_BIRLESIM_DAL_MADDE ile dalın kendi maddesinde dal, ötekilerde ana kazanır; üye hazırlıkta bütün-harita yazmaz (6e42b965)

## Nasıl yakalanır
[soylendi] git merge-tree main <laptop dalı> eski ve yeni sürücüyle; tests/test_kos_durmasin_1210.py BirlesimTercihTesti
