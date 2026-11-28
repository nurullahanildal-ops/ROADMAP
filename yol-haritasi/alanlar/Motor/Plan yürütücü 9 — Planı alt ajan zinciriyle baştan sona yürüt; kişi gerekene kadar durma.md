---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (9. parça)

- [/] **46** Ders döngüsü: çözüm maddesi taslak dersi doldurur, ders bağlanmadan engel kapanmaz; tekrar eden sınıf paket kuralı ya da kapı önerisine döner [id:: mot-kos-46] [dependsOn:: mot-kos-43] ^mot-kos-46
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P2
  - dosyalar:: motor/yolharitasi/islem.py, motor/yolharitasi/kalip.py, motor/yolharitasi/bilgi.py
  - sade:: Çözülen her sorundan ders kalsın ve aynı hata bir daha olmasın.
- [ ] **47** yh sorunlar --ozet: tür ve sınıf dağılımı, açık kalma süresi, yanlış alarm ve dersli kapanış oranı; panelde şerit [id:: mot-kos-47] ^mot-kos-47
  - boyut:: S
  - efor:: sonnet-medium
  - oncelik:: P2
  - dosyalar:: motor/yolharitasi/beyin.py, motor/yolharitasi/cli.py, motor/yolharitasi/haritaveri.py
  - sade:: Sorun mekanizmasının iyileştiği sayıyla görünsün.
- [!] **50a** Kurtarma: kayıp 22:24 hâli ve 22:25 sonrası üç yollu birleştirildi, yedek ref'ler, tek commit [id:: mot-kos-50a] [dependsOn:: mot-kos-51] ^mot-kos-50a
  - ust:: mot-kos-50
  - kabul:: Durdur kodu, MOT-KOS-40…45, F-0022/23/24 maddeleri ve olaylar geri; yh dogrula 0 hata; commit
  - efor:: opus-high
  - sade:: Silinen iki buçuk saatlik iş geri getirildi ve kaydedildi.
  - sorun:: S-0038
- [x] **50b** Önleme: işçi oturumunda git stash, checkout --, restore, reset --hard, clean reddedilir; önceden var olan test hatası için geçici worktree [id:: mot-kos-50b] ^mot-kos-50b
  - ust:: mot-kos-50
  - kabul:: geçici depoda işçi kancası bu komutları reddeder, git okuma komutları geçer; paket Yasak satırında yazılı; önceden var olan hata denetimi stash'siz (test)
  - efor:: opus-high
  - sade:: Koşu işçisi başka işleri silebilecek git komutlarını artık çalıştıramaz.
  - dosyalar:: motor/yolharitasi/koruma.py, motor/yolharitasi/kanca.py, hooks/hooks.json, kur_kullanici.py, tests/test_koruma.py, tests/test_baslatici.py, tests/test_eklenti.py, skills/yh/reference/kos.md, commands/yh-kos.md, commands/yh-gece.md, docs/TASARIM.md
  - kanit:: test 18/18 tests/test_koruma.py; tüm takımda yalnız S-0038'deki 4 önceden kırık test düşüyor (991 test); ruff temiz (kalip.py önceden); kanca canlı: bu oturumda git clean -f reddedildi; mypy çalışmadı (Uygulama Denetimi); dosya: motor/yolharitasi/koruma.py
- [ ] **50c** Kalan stash@{0} (19:45) ve yedek ref'lerin akıbeti: MOT-BAS-28/29 kodu taşınınca temizlenir [id:: mot-kos-50c] ^mot-kos-50c
  - ust:: mot-kos-50
  - kabul:: kişi onayıyla stash ve refs/yh-kurtarma silinir ya da kalır
  - efor:: sonnet-medium
  - kisi:: karar
  - sade:: Kurtarma yedekleri iş bitince kişinin onayıyla temizlenir.
  - onay:: kişi 2026-11-28 panelden: onay
- [ ] **50d** Önceki iz: işçi maddeyi almadan motor ucuzca bakar (eski bitti olayı, commit mesajında kod, kodda kod adı); iz varsa paket önce doğrula der, yeniden yazdırmaz [id:: mot-kos-50d] ^mot-kos-50d
  - ust:: mot-kos-50
  - kabul:: izli maddede paket Önceki iz satırı ve doğrula-önce talimatı taşır, izsizde taşımaz; ek okuma yok, motor git ve olay günlüğünden bulur (test)
  - efor:: opus-high
  - sade:: Koşu bir işe başlamadan önce o işin daha önce yapılıp yapılmadığına bakar.
- [ ] **50e** Oto commit: her biten maddede (koşu ve elle) maddenin dosyaları açık dala commit; sahipsiz girmez; push yok; ayarla kapatılır [id:: mot-kos-50e] ^mot-kos-50e
  - ust:: mot-kos-50
  - kabul:: geçici depoda koşu ve elle bitti maddenin dosyalarını commit eder, başka dosya girmez; gizli dosya girmez; ayar kapalıyken commit yok (test)
  - efor:: opus-high
  - sade:: Biten her işin dosyaları kendiliğinden kaydedilir; kaydedilmemiş iş birikmez.
  - dosyalar:: motor/yolharitasi/islem.py, motor/yolharitasi/cli.py, motor/yolharitasi/kos.py, tests/test_kos.py
