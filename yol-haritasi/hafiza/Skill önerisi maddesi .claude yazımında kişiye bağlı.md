# Skill önerisi maddesi .claude yazımında kişiye bağlı

- Tarih: 2026-12-04

## Belirti
'skill' türü sorun tekrar tekrar açılıp kapanıyor (S-0055, S-0058, S-0064, S-0075); işçi taslağı yazıyor, .claude/skills yazımı izin denetimine takılıyor

## Sebep
.claude/ işçiye kapalı korunan yol; madde kişinin kopyalaması olmadan kapanamıyor

## Çözüm
Taslağı geçici klasöre yaz, andığı yolları denetle, kişiye PowerShell kopyalama komutuyla yh sor; dönüşte dosya varlığı ve içeriği doğrulanıp yh bitti

## Nasıl yakalanır
Madde 'Skill önerisi' ise önce .claude/skills/<ad>/SKILL.md var mı ve commit'li mi bak; varsa yeniden yazma
