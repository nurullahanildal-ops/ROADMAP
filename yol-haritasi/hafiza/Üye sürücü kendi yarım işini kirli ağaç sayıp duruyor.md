# Üye sürücü kendi yarım işini kirli ağaç sayıp duruyor

- Tarih: 2026-12-07

## Belirti
[soylendi] İşçi zaman aşımı sonrası 'motor kodu değişti' yeniden başlatması, ardından 'DUR ekip: çalışma ağacı temiz değil'

## Sebep
[soylendi] Yeniden başlatma commit'siz dosya zamanına bakıyordu; ön koşul kendi [/] maddesinin dalındaki yarım işi ayırmıyordu

## Çözüm
[soylendi] Motor izi HEAD ağacından; kendi [/] dalındaki yarım iş sürer, başka dala geçerken adlı stash'e alınır

## Nasıl yakalanır
[soylendi] tests/test_ekip_kos.py yarım iş testleri
