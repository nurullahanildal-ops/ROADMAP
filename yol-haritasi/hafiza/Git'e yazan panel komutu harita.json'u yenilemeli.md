# Git'e yazan panel komutu harita.json'u yenilemeli

- Tarih: 2026-12-03

## Belirti
[soylendi] Panelde Commit et onaylandı, commit'ler yapıldı ama Koşu sonu (13) ve açık düğme kaldı

## Sebep
[soylendi] yh commit/birlestir/push/depo uygula git'e yazıp _durum/harita.json'u yenilemiyordu; eklenti gonder() diskteki eski dosyayı yolluyordu

## Çözüm
[soylendi] cli'de bu dört uygula dalı finally ile _istek_panel_yenile çağırır (kısmi commit de görünsün)

## Nasıl yakalanır
[soylendi] tests/test_kosislem_panel_yenile.py; panel durumu değiştiren her yeni cli komutunda harita.json yenileniyor mu bak
