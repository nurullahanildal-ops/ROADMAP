# Alt süreç çıktısı testte stdout None geliyor

- Tarih: 2026-11-28

## Belirti
[soylendi] capture_output + text ile çalışan test bir kabukta geçiyor, ötekinde r.stdout None (TypeError)

## Sebep
[soylendi] Windows'ta çocuk Python borudan cp1254 basar; ebeveyn utf-8 çözemeyince okuyucu iş parçacığı ölür, stdout None kalır. PowerShell'de PYTHONIOENCODING=utf-8 tanımlı olduğu için gizleniyordu

## Çözüm
[soylendi] Testte çocuğun env'ine PYTHONIOENCODING=utf-8 yaz

## Nasıl yakalanır
[soylendi] Testi Git Bash'te de çalıştır; stdout None = kodlama
