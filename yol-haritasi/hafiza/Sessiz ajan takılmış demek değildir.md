# Sessiz ajan takılmış demek değildir

- Tarih: 2026-12-10

## Belirti
[soylendi] Canlı koşu paneli 10 dk araç/olay gelmeyen ajanı 'sorun var / takılmış olabilir' gösteriyordu, ama bakacak ya da müdahale edecek düğme yoktu.

## Sebep
[soylendi] Sessizlik yalnız stream-json'da tool_use gelmedi demek: uzun test, model düşünmesi, ağ beklemesi ve gerçek takılma aynı görünür; ayırmak için sürece bakmak gerekir.

## Çözüm
[soylendi] ajan_denetle: işçinin süreç ağacı (Toolhelp32) + 3 sn CPU örneği. Süreç yok: yuva boşalır, madde kuyruğa. CPU / alt süreç: dokunma. Boşta ve [kos] takili_sn (20 dk) aşıldı: yalnız işçi kapanır, sürücü deneme sayar. Panel 'Kontrol et' (operasyon kontrol denetle).

## Nasıl yakalanır
[soylendi] tests/test_ajan_denetle.py; sessizlik eşiğiyle tek başına işçi öldüren kod yazma, önce ağaç + CPU.
