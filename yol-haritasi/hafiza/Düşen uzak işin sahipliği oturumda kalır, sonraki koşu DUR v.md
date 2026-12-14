# Düşen uzak işin sahipliği oturumda kalır, sonraki koşu DUR verir

- Tarih: 2026-12-05

## Belirti
[soylendi] Sağlık uzak işi düşürdükten sonra koşu 'başka oturumda sürüyor (oturum laptop-y)' ile iki kez çıktı

## Sebep
[soylendi] Kapanmayan [/] maddenin sahibi uzak yuva oturumu; olayları taze olduğu için oturum_sn (1 saat) dolana dek canlı sayılır

## Çözüm
[soylendi] Düşen iş 0 döner, ana iş parçacığında madde_kapat sahipliği boş oturumlu devral olayıyla bırakır (yuva boşalmadan: öbür yuva erken alamaz)

## Nasıl yakalanır
[soylendi] tests/test_denetci_uzak_erken.py: düşme sonrası sahiplik.engel başka yuva için None
