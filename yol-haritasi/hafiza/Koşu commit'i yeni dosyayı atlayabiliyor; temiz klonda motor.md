# Koşu commit'i yeni dosyayı atlayabiliyor; temiz klonda motor kırık kalır

- Tarih: 2026-11-28

## Belirti
[soylendi] harita_sayfa.py ve 12 test dosyası hiç commit'lenmemişti; HEAD cli/gorunum/kanca'da harita_sayfa içe aktarıyordu

## Sebep
[soylendi] Kesin sebep bulunmadı; madde commit'i yazı kaydı ile farkın kesişimini alıyor, dosyayı yazma kancasından geçmeden (Bash ile) yazan işçinin yeni dosyası kayda girmeyebilir

## Çözüm
[soylendi] Elle commit (65fefd9). Gece sonunda temiz worktree'de tam test koş: git worktree add --detach <geçici> HEAD; unittest discover

## Nasıl yakalanır
[soylendi] git status'ta ?? motor/ ya da tests/ dosyası kalıyorsa ve HEAD onu içe aktarıyorsa; temiz worktree testi kırılır
