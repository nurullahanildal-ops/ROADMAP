# Ekip üye kipinde gece koşusu kendi yazdığı harita notlarına takılıp durdu

- Tarih: 2026-12-05

## Belirti
[soylendi] Laptopta /yh-kos gece: DUR ekip: çalışma ağacı temiz değil; dal yh/gece-TARİH açılmış, 5 harita notu (Roadmap, SIMDI, Bitiş, alan notlarında oncelik:: P2) değişmiş

## Sebep
[soylendi] Gece kipi önce gece dalı açıyor, hazırlık sıralamayı harita notlarına yazıyor; ekip on_kosul ağacın tamamen temiz olmasını istiyordu. Yeni makinede _durum boş olduğu için üretilen notlar da farklı çıkıyor.

## Çözüm
[soylendi] Üye rolünde gece_dali açılmaz. on_kosul yalnız yol-haritasi/**.md kirine izin verir; dal_ac bunu stash'leyip yeni dala geri koyar, çakışırsa stash'te bırakır (kayıp yok).

## Nasıl yakalanır
[soylendi] tests/test_ekip_kos.py: test_uye_harita_notu_degisikligi_dala_tasinir, test_uyede_gece_dali_acilmaz
