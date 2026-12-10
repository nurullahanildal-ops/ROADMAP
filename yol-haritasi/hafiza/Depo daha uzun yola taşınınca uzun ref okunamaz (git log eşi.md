# Depo daha uzun yola taşınınca uzun ref okunamaz (git log eşit değil)

- Tarih: 2026-12-10

## Belirti
Kopya hash'i eşit ama kopyada git log --all boş / 'bad object refs/codex/...' uyarısı

## Sebep
Yeni kök daha uzun; derin ref yolu (Codex checkpoint) 260 karakteri aşıyor, core.longpaths kapalı

## Çözüm
Kopyada git config core.longpaths true; sonra git log --all eşitliği yeniden sınanır

## Nasıl yakalanır
Taşıma sonrası log eşitliği false ise önce git -c core.longpaths=true log --all ile dene
