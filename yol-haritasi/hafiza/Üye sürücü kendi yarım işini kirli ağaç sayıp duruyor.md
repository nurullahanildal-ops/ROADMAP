# Üye sürücü kendi yarım işini kirli ağaç sayıp duruyor

- Tarih: 2026-12-07

## Belirti
İşçi zaman aşımı sonrası 'motor kodu değişti' yeniden başlatması, ardından 'DUR ekip: çalışma ağacı temiz değil'

## Sebep
Yeniden başlatma commit'siz dosya zamanına bakıyordu; ön koşul kendi [/] maddesinin dalındaki yarım işi ayırmıyordu

## Çözüm
Motor izi HEAD ağacından; kendi [/] dalındaki yarım iş sürer, başka dala geçerken adlı stash'e alınır

## Nasıl yakalanır
tests/test_ekip_kos.py yarım iş testleri
