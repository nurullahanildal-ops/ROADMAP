# Skill önerisi maddesi .claude yazımında kişiye bağlı

- Tarih: 2026-12-04

## Belirti
[soylendi] 'skill' türü sorun tekrar tekrar açılıp kapanıyor (S-0055, S-0058, S-0064, S-0075); işçi taslağı yazıyor, .claude/skills yazımı izin denetimine takılıyor

## Sebep
[soylendi] .claude/ işçiye kapalı korunan yol; madde kişinin kopyalaması olmadan kapanamıyor

## Çözüm
[soylendi] Güncel kural (EKO-KSF-10): ana oturum .claude/skills/<ad>/SKILL.md dosyasını doğrudan yazar, andığı yolları denetler, yh bitti. Kişiye kopyalama komutu verilmez; yazım reddedilirse dolanma, yh sor ile izin iste. Eski yol (taslak + kişinin PowerShell ile kopyalaması) geçersiz

## Nasıl yakalanır
[soylendi] Madde 'Skill önerisi' ise önce .claude/skills/<ad>/SKILL.md var mı ve commit'li mi bak; varsa yeniden yazma
