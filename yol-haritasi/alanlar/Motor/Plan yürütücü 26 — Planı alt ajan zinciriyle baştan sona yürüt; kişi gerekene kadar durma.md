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
