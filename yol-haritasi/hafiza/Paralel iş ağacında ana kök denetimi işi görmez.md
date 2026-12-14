# Paralel iş ağacında ana kök denetimi işi görmez

- Tarih: 2026-12-02

## Belirti
[soylendi] Paralel koşuda işçi listesi dışındaki dosyalara yazabiliyordu; yazma sınırı hiç ihlal bildirmiyordu

## Sebep
[soylendi] kos.yazma_ihlali ana kökün git status farkına bakar; paralel işin değişikliği iş ağacı dalında commit'li ve birleşince ana kökte temiz görünür

## Çözüm
[soylendi] Birleştirmeden önce dalın merge-base..dal farkı denetlenir (paralel_sinir): başka çalışan yuvanın dosyası ihlal (birleşmez, seri), sahipsiz dosya genişleme kaydı

## Nasıl yakalanır
[soylendi] Bir denetim 'şimdiki ağaç' farkına bakıyorsa, iş başka ağaçta / dalda yapılıp commit'lenince ne görür diye sor; paralel yol için gerçek git ile uçtan uca test yaz
