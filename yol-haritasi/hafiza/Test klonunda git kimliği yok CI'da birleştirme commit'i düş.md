# Test klonunda git kimliği yok: CI'da birleştirme commit'i düşer

- Tarih: 2026-12-09

## Belirti
GitHub Actions'ta test_guncelle 2 test kırmızı: unable to auto-detect email address; yerelde yeşil

## Sebep
Test klonu genel git kimliğine dayanıyordu; koşucuda user.email yok

## Çözüm
Test, klonda yerel user.name / user.email yazar

## Nasıl yakalanır
Yerelde GIT_CONFIG_GLOBAL boş dosya + GIT_CONFIG_NOSYSTEM=1 ile takım koşulur
