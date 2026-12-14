# Kişi kararı kodu silince ona bağlı açık madde ve sorun açık kaldı

- Tarih: 2026-12-07

## Belirti
[soylendi] S-0081 / MOT-KOS-118 [!] iki gün 'senden bekleyen' olarak her devrette yazıldı; maddenin değiştirdiği uzak_yuva.py main'de yoktu

## Sebep
[soylendi] K-0321 SSH ajan yuvasını sildi; 117a-d ve 120 iptal edildi ama 118 dalda bekliyordu ve listeye girmedi

## Çözüm
[soylendi] MOT-KOS-118 K-0321 gerekçesiyle iptal, S-0081 kapatıldı

## Nasıl yakalanır
[soylendi] Açık maddenin dosyalar:: alanındaki dosya main'de yoksa (git cat-file -e main:YOL) madde iptal adayı; silme kararı verilince o dosyalara bağlı açık maddeleri tara
