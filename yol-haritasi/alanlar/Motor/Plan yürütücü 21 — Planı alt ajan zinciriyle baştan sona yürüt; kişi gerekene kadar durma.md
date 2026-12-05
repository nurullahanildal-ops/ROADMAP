---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (21. parça)

- [ ] **114** Koşu durunca CANLI.md eski kalıyor; kişi koşunun sürdüğünü sanıyor [id:: mot-kos-114] ^mot-kos-114
  - kabul:: 1) canli_temizle (madde kaydı kalkınca) ve canli_bitir (sürücü çıkınca) CANLI.md'yi silmez, ilk satırı '# Son yürüyen: <KOD> — bitti HH:MM:SS (<neden>)' yapar; adım listesi kalır; neden kos_sur_bitti olayının nedeni (DUR …, limit, kişi yazdı). 2) Paralel yuvada (MOT-KOS-71b) başka yuva doluyken not kapanmaz; yalnız biten yuvanın maddesi notta ise kapanır. 3) Harita eklentisi ve kokpit bandı (MOT-HRT-28c): kos_canli.json yokken ya da canli_bayat bayat derken CANLI.md canlı sayılmaz, 'son yürüyen' gösterilir. 4) TDD: önce kırmızı test; durumlar: sürücü DUR ile çıktı, madde kaydedildi, bayat dosya, paralel yuva; yeni test dosyasında (var olan test_kos / test_harita_canlimd / test_harita_cevap_akisi beklentileri gerekirse güncellenir); sonra tam takım. 5) Ders: yh ders ekle (belirti / sebep / çözüm / nasıl yakalanır). Kapsam yalnız motor + eklenti; başka proje deposuna dokunulmaz; push yok.
  - efor:: sonnet-medium
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/kos.py, eklenti/yh-harita/extension.js, tests/test_kos_canlimd_kapanis.py
  - kaynak:: kişi raporu 2026-12-04: başka projede koşu DUR ile çıktı (kapı: kişi), kos_canli.json silindi ama CANLI.md 'Şimdi yürüyen' gösterdi; sebep canli_bitir / canli_temizle ADIM_NOTU'na dokunmuyor, _adim_notu_ac yalnız yeni maddede yazıyor
  - sade:: Koşu durunca canlı not 'son yürüyen — bitti' olur; kişi koşu sürüyor sanmaz.
  - kanit:: test 1028/1028 (paket test satırı + yeni test_kos_canlimd_kapanis 9 test) · ruff/mypy temiz
- [x] **117** Uzak yuva istemi stdin yerine dosyayla gitsin; 4 KB üstü istemde uzak betik takılıyor [id:: mot-kos-117] ^mot-kos-117
  - kabul:: 1) İstem ssh stdin'inden gitmez: aynı ssh ayarıyla (scp/sftp, BatchMode) uzak çıktı klasörüne dosya olarak gider; betik dosyadan UTF-8 okur, iş sonunda dosyayı siler. 2) TDD: önce kırmızı test; 20 000+ karakterlik çok baytlı (Türkçe) istemle argv / betik testi; stdin kullanılmadığı testle görülür. 3) Gerçek makine ölçümü kişi onayıyla: makineler.toml'da laptop yuva 0 → 1, uzak yuvada ≥ 20 KB istemle iş çıkış 0, süre yazılır; olmazsa yuva yine 0 bırakılır. 4) Ders: yh ders ekle (belirti / sebep / çözüm / nasıl yakalanır). Push yok.
  - boyut:: M
  - efor:: opus-high
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/uzak_yuva.py, motor/yolharitasi/uzak_ssh.py, tests/test_uzak_yuva_istem_dosya.py
  - kaynak:: kişi isteği 2026-12-04: laptop uzak yuvası denetimi; yeniden üretim: 2000 karakter (~4 KB) istem 0.7 sn geçer, 3000+ karakter (~6 KB) 40 sn'de stdin EOF gelmez; MOT-BAS-153 ve MOT-PRJ-1b uzak betikte ReadToEnd'de takıldı (iş ağacı yok, claude başlamadı), sağlık 618 / 810 sn'de düşürdü
  - sade:: Uzak bilgisayara iş tarifi dosya olarak gitsin; uzun tarifte iş takılmasın.
  - soru:: MOT-KOS-117 kod+test hazır (istem uzağa dosyayla gidiyor). Gerçek ölçüm için makineler.toml'da laptop yuvasını 0'dan 1'e alıp ≥20 KB istemle bir iş koşayım mı? Olmazsa yuva yine 0'a döner.
  - karar:: K-0296
  - secenek:: Evet, laptop yuva 1 yap ve 20 KB istemle dene
  - secenek:: Hayır, ölçümü sonra elle yaparım; maddeyi ölçümsüz açık bırak
  - oneri:: Evet, laptop yuva 1 yap ve 20 KB istemle dene
- [/] **118** Uzak iş hiç başlamadıysa sağlık 90 sn'de düşürsün ve uzakta kalan süreci kapatsın [id:: mot-kos-118] ^mot-kos-118
  - kabul:: 1) Uzak yuvada adım 0 ve uzak iş ağacı yoksa (denetci uzak yoklaması) eşik 90 sn; iş başladıktan sonraki mevcut eşik değişmez. 2) İş düşürülünce uzakta o işin betik süreci (powershell, oturum adı / iş ağacı yolu komut satırında) kapatılır; yalnız yh betiği olduğu doğrulanan süreç. 3) Düşen iş 'başka oturumda sürüyor' diye koşuyu durdurmaz: sahiplik hemen bırakılır (bugün iki kez DUR MOT-BAS-153 ... laptop-y). 4) TDD: önce kırmızı test (sahte yoklama: adım 0 + ağaç yok → 90 sn'de düşer; ağaç var → düşmez; uzak kapatma çağrısı). 5) Ders. Push yok.
  - boyut:: S
  - efor:: sonnet-medium
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/denetci.py, motor/yolharitasi/uzak_yuva.py, tests/test_denetci_uzak_erken.py
  - kaynak:: kişi isteği 2026-12-04: laptop denetimi; uzak iş takıldığında 618 / 810 sn boşa gitti, laptopta 40 yetim powershell kaldı, koşu 20:20 ve 20:24'te DUR ile çıktı
  - sade:: Uzak bilgisayarda iş hiç başlamazsa 1,5 dakikada fark edilsin, geride süreç kalmasın.
  - soru:: Uzak iş erken düşürme kodu hazır, testler geçti. Kapanmak için laptopta gerçek deneme gerekiyor; nasıl doğrulansın?
  - secenek:: Birleşince ana oturum laptopta gerçek deneme koşsun
  - secenek:: Sahte ssh testleri yeter, benim onayımla kapansın
  - oneri:: Birleşince ana oturum laptopta gerçek deneme koşsun
  - bulunan:: 0/1
  - karar:: K-0302
- [ ] **119** Sürücünün tam test takımı uzak makinede koşsun; ana makinenin işlemcisi ajanlara kalsın [id:: mot-kos-119] ^mot-kos-119
  - kabul:: 1) [kos] tam_takim_makine = "<ad>" açıksa sürücünün tam takımı (5 işte bir, commit'li HEAD) yh uzak yoluyla o makinede koşar; sonuç, düşen testler ve süre kos_tam_takim olayına aynı biçimde yazılır. 2) Makinenin Python komutu ayarla verilir (makineler.toml , varsayılan 'py -3'): laptopta 3.12 yok, 3.14 var. 3) Makine kapalı / ulaşılamaz / yük eşiği aşılmışsa yerelde koşar (bugünkü yol), neden olaya yazılır. 4) TDD: önce kırmızı test (sahte uzak çalıştırıcı). 5) Ölçüm: aynı HEAD'de yerel tam takım süresi ↔ laptop süresi yazılır (bugün yerel 243–1778 sn); uzak daha yavaşsa ayar kapalı bırakılır. Push yok.
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P2
  - dosyalar:: motor/yolharitasi/kos.py, motor/yolharitasi/makine.py, tests/test_tam_takim_uzak.py
  - kaynak:: kişi isteği 2026-12-04: laptopu yalnız test için kullanma kararı; yh uzak laptop 16 test 7.4 sn (gönderme dahil) çalışıyor; tam takım yerelde 4–30 dk, 3 ajanla yarışıyor
  - sade:: Uzun tam test turu ikinci bilgisayarda koşsun, ana bilgisayar ajanlara kalsın.
