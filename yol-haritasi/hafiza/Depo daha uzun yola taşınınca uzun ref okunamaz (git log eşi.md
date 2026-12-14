# Depo daha uzun yola taşınınca uzun ref okunamaz (git log eşit değil)

- Tarih: 2026-12-10

## Belirti
[soylendi] Kopya hash'i eşit ama kopyada git log --all boş / 'bad object refs/codex/...' uyarısı

## Sebep
[soylendi] Yeni kök daha uzun; derin ref yolu (Codex checkpoint) 260 karakteri aşıyor, core.longpaths kapalı

## Çözüm
[soylendi] Kopyada git config core.longpaths true; sonra git log --all eşitliği yeniden sınanır

## Nasıl yakalanır
[soylendi] Taşıma sonrası log eşitliği false ise önce git -c core.longpaths=true log --all ile dene
