---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (26. parça)

- [x] **119d** Uzak tam takım laptopta zamanlanmış görevle koşsun; SSH yalnız tetikler [id:: mot-kos-119d] ^mot-kos-119d
  - ust:: mot-kos-119
  - kabul:: Laptopta SSH oturumunda py.exe Uygulama Denetimi'ne takılıyor (119c kanıtı), kişinin açık oturumunda çalışıyor (2026-12-08 laptop MCP ile py -3 yh.py çalıştı). uzak_ssh yalnız tetikler: laptopta 'Interactive only' zamanlanmış görev (schtasks, kişi oturumu) iş dosyasını alır, uzak tam takımı koşar, sonucu çıktı klasörüne yazar; SSH çıktıyı bekleyip okur (zaman aşımı, görev zaten koşuyorsa ikinci kez başlatmaz). Görev kaydı bir kez kişi onayıyla, güvenlik ayarı gevşetilmez. Birim testleri sahte ssh/schtasks ile; sonra 119c bu yoldan gerçek laptopta koşar
  - efor:: opus-high
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/uzak_ssh.py,motor/yolharitasi/uzak.py,motor/yolharitasi/kos.py,tests/test_tam_takim_uzak.py
  - kaynak:: 2026-12-08 kişi onayı: 119c SSH py engeli, zamanlanmış görev yolu
  - sade:: Laptopta testler güvenlik engeline takılmasın diye açık oturumdaki görevle koşsun
  - soru:: Yeni maddelerde yer / sıra: MOT-KOS-119d sırasız olabilir: MOT-BEY-13b ile aynı dosya (motor/yolharitasi/kos.py), aralarında bağ yok (+1 madde daha). Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - soru_makine:: ana
  - karar:: K-0545
  - kanit:: test 23/23 tests/test_tam_takim_uzak.py · test 1224/1224 paket listesi (skipped=9) · dosya: motor/yolharitasi/uzak.py · dosya: motor/yolharitasi/kos.py · ruff temiz; mypy bu oturumda koşamadı (Uygulama Denetimi mypy DLL'ini engelledi) · yerel PowerShell uçtan uca duman: iş yaz + görev eylemi + git worktree + sonuç okundu · görev kaydı laptopta yapılmadı (kişi onayı, MOT-KOS-119e)
  - bulunan:: 0/1
- [ ] **131** Koşu iki makinede kişi durdurana dek sürer (2026-12-08 duruş analizi) [id:: mot-kos-131] ^mot-kos-131
  - kabul:: 3 günlük olay günlüğündeki duruş sebepleri tek tek giderilir; her biri testle
  - efor:: opus-high
  - oncelik:: P0
  - kaynak:: 2026-12-08 kişi isteği: iki bilgisayarda koşu basit şeyler için durmadan sonuna kadar gitsin
  - sade:: Koşu basit sebeplerle durmasın, iki bilgisayar da boş kalmasın
  - [?] **131a** Panel, Ajan başlat ve fikir yürütücü sürücüyü gece kipinde açar [id:: mot-kos-131a] ^mot-kos-131a
    - kabul:: 29 'dur isteği (kişi döndü)' duruşunun 22'si kos kipinde açılan sürücülerdendi; kosBaslatKomutu, ikinci.kosa_ver, surucu.kos_adimi --kip gece verir
    - efor:: opus-high
    - oncelik:: P0
    - dosyalar:: eklenti/yh-harita/extension.js,motor/yolharitasi/ikinci.py,motor/yolharitasi/surucu.py,motor/yolharitasi/cli.py,tests/test_eklenti_proje.py,tests/test_ikinci_dugme.py,tests/test_surucu_3b.py
    - kaynak:: 2026-12-08 duruş analizi (olaylar.jsonl, iki makine)
    - sade:: Panel düğmeleri koşuyu başlatınca kişi sohbete yazdı diye durmasın
    - soru:: Yeni maddelerde yer / sıra: MOT-KOS-131a sırasız olabilir: EKO-KTL-3c ile aynı dosya (motor/yolharitasi/cli.py), aralarında bağ yok (+3 madde daha). Ne yapılsın?
    - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
    - secenek:: Maddeler böyle kalsın
    - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
    - soru_makine:: ana
  - [x] **131b** ekip dinle turu bekçilik yapar: ölü ya da limitte duran gece koşusu dirilir [id:: mot-kos-131b] ^mot-kos-131b
    - kabul:: Ayrı yh-kos-bekci görevi 2026-11-28'den beri ölü, laptopta hiç yoktu; dinle sürücü yoksa kos.bekci çağırır ([kos] bekci = false kapatır), kişinin durdurduğu koşuyu başlatmaz
    - efor:: opus-high
    - oncelik:: P0
    - dosyalar:: motor/yolharitasi/ekip_uzak.py,tests/test_ekip_uzak.py
    - kaynak:: 2026-12-08 duruş analizi (olaylar.jsonl, iki makine)
    - sade:: Koşu çökerse ya da limitte durursa iki bilgisayarda da kendiliğinden yeniden başlasın
    - kanit:: test 22/22 tests.test_ekip_uzak (bekçi çağrılır / canlıyken çağrılmaz / ayar kapalı / dur isteğinde başlatmaz) · tam takım 3703 OK · ruff/mypy temiz
