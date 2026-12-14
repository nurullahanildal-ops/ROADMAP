# Sahte ssh testleri gerçek uzak makine hatalarını yakalamaz

- Tarih: 2026-12-04

## Belirti
[soylendi] 105a-d testleri yeşildi; gerçek makinede 8 ayrı hata çıktı (ssh, CLIXML, regex, argparse, git adresi, gizli kapı).

## Sebep
[soylendi] Sahte çalıştırıcı PowerShell kaçışını, OpenSSH uyarılarını, Windows git yol biçimini ve CLI ayrıştırmayı sınamıyor.

## Çözüm
[soylendi] Uzak özelliğin son maddesi gerçek iki makinede uçtan uca denenir; CLI ayrıştırma testi parse_args ile yazılır.

## Nasıl yakalanır
[soylendi] Uzak / ssh özelliği 'bitti' denmeden önce gerçek makinede denetle + uzak + uzak yuva koşusu var mı?
