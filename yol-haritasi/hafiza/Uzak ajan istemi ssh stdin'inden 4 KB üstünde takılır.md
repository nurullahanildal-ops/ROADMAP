# Uzak ajan istemi ssh stdin'inden 4 KB üstünde takılır

- Tarih: 2026-12-04

## Belirti
[soylendi] Uzak yuvada iş dakikalarca 'çalışıyor' görünür, adım 0; laptopta iş ağacı yok, claude başlamamış; sağlık 600+ sn sonra düşürür, uzakta powershell yetim kalır

## Sebep
[soylendi] Windows OpenSSH + uzak PowerShell sarmalayıcısında ~4 KB üstü stdin'in sonu (EOF) uzaktaki ReadToEnd'e ulaşmıyor; küçük deneme istemi (105f) geçtiği için görülmedi

## Çözüm
[soylendi] İstemi stdin yerine dosya olarak gönder (MOT-KOS-117); düzelene kadar makineler.toml yuva = 0 (makine yalnız yh uzak / test)

## Nasıl yakalanır
[soylendi] Uzak yolu gerçek boyutlu girdiyle dene: 200, 2000, 8000, 30000 karakter; süreç ağacında betiğin ilk satırda beklediğine bak (CPU ~0, alt süreç yok)
