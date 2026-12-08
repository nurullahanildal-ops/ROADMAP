---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (27. parça)

- [x] **131e** Üye ileri sararken üretilen görünüm farkı engel olmaz [id:: mot-kos-131e] ^mot-kos-131e
  - ust:: mot-kos-131
  - kabul:: Laptop SIMDI/Roadmap/Bitiş yerel üretimle kirliydi, --ff-only reddetti, ana dal 5 commit geride kaldı; üye ileri sarmadan önce yalnız bu dört üretilen notu geri alır
  - efor:: opus-high
  - oncelik:: P0
  - dosyalar:: motor/yolharitasi/ekip_esit.py,tests/test_ekip_esit.py
  - kaynak:: 2026-12-08 duruş analizi (olaylar.jsonl, iki makine)
  - sade:: Laptop ana dalı yerel görünüm dosyası yüzünden geride kalmasın
  - kanit:: test 12/12 tests.test_ekip_esit (kirli SIMDI.md ile ileri sarar) · tam takım 3703 OK · ruff/mypy temiz
- [x] **131f** Tam takım: öldürülen koşu kesildi sayılır; kur testi dalsız klonda düşmez; hazır iş sayımı havuzu saymaz [id:: mot-kos-131f] ^mot-kos-131f
  - ust:: mot-kos-131
  - kabul:: 12-08 14:09 koşusu 0x40010004 ile öldü, 'kırık 422' yazıldı; test_guncelle_kurulumu_kaynaktan_ceker ayrık HEAD'li tam takımda 9 kez düştü (klon dalsız, git pull 'not on a branch'); '82 açık yaprak' 64 havuz yaprağını sayıyordu
  - efor:: opus-high
  - oncelik:: P0
  - dosyalar:: motor/yolharitasi/kos.py,tests/test_kos_tam_takim.py,tests/test_kur.py
  - kaynak:: 2026-12-08 duruş analizi (olaylar.jsonl, iki makine)
  - sade:: Yalancı kırık test sonucu ve yanlış açık iş sayısı kişiyi yanıltmasın
  - soru:: Yeni maddelerde yer / sıra: MOT-KOS-131f sırasız olabilir: MOT-BEY-13b ile aynı dosya (motor/yolharitasi/kos.py), aralarında bağ yok (+3 madde daha). Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - soru_makine:: ana
  - karar:: K-0553
  - kanit:: test 32/32 tests.test_kos_tam_takim tests.test_tam_takim_uzak tests.test_tam_takim_agac_122 · test_kur eski hâli ayrık worktree'de düştü, yenisi geçti · tam takım 3703 OK · ruff/mypy temiz
- [x] **132** Boştaki makine kendi kapsamı dışından uygun işi ödünç alır [id:: mot-kos-132] ^mot-kos-132
  - kabul:: [kos.makine.<ad>] yalniz kapsamında hazır iş yokken seçim bütün projeye genişler (ayar [kos.makine.<ad>] bosta_hepsi = true; laptop için açılır). Kapsam içi iş her seçimde önce gelir. Ödünç seçimde mevcut kurallar aynen geçerli: makine:: başka makineye bağlı madde, başka makinede sahipli madde / sıra zinciri / bağımlı iş, alan ve dosya çakışması elenir. Masaüstüne özgü açık maddelere makine:: ana yazılır (Gitea sunucusu, masaüstü C: envanteri, yönetici kurulumu; örn. EKO-GIT-10). Olay kos_odunc, durum satırında 'ödünç iş: KOD'. Testler: kapsam boşken başka alandan alır; makine:: ana maddeyi laptop almaz; kapsamda iş varken dışarıdan almaz; ayar yoksa eski davranış; askiya_al üyede yine soru yazmaz
  - efor:: opus-high
  - oncelik:: P0
  - dosyalar:: motor/yolharitasi/sira.py,motor/yolharitasi/kos.py,motor/yolharitasi/sahiplik.py,.yolharitasi.toml,tests/test_kos_odunc.py
  - kaynak:: 2026-12-08 kişi isteği: laptop boşta kalınca başka işleri de alsın
  - sade:: Laptop kendi işi bitince boş beklemesin, başka alandaki uygun işi de alsın
  - soru:: Yeni maddelerde yer / sıra: MOT-KOS-132 sırasız olabilir: MOT-BEY-13b ile aynı dosya (motor/yolharitasi/kos.py), aralarında bağ yok (+2 madde daha). Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - soru_makine:: ana
  - karar:: K-0555
  - kanit:: test 2072/2072 (etkilenen 197 dosya + tests.test_kos_odunc 11 test; ayrıca 11 yavaş test atlandı) · ruff/mypy temiz · dosya: tests/test_kos_odunc.py · dosya: motor/yolharitasi/sahiplik.py · dosya: .yolharitasi.toml · makine:: ana 10 açık Ekosistem maddesine yazıldı (GIT-10, KTL-3c, DSK-2/3/4/5b, DOG-1/5, BYN-1c, VRZ-2a) · gerçek iki makinede koşulmadı (çıplak depo + iki yerel klon)
