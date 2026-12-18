---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (21. parça)

- [x] **164** Önlem: uvx mypy Uygulama Denetimine takılırsa modül olarak çalıştır [id:: mot-bas-164] ^mot-bas-164
  - oncelik:: P1
  - ders:: uvx mypy Uygulama Denetimine takılırsa modül olarak çalıştır
  - kaynak:: ders uvx mypy Uygulama Denetimine takılırsa modül olarak çalıştır
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: test 1/1 · dosya: tests/test_katman_mypy_164.py · ruff temiz · mypy 158 dosya temiz
- [x] **165** Sorgu düzeltmesi: Motor bulgusu 'yarım proje koşusunu tek komutla başlatan akış yok' yanlış: `yh y [id:: mot-bas-165] ^mot-bas-165
  - efor:: sonnet-medium
  - bulundu:: mot-bas-46
  - alinti:: motor/yolharitasi/cli.py:1851#0b8d9277
  - oncelik:: P3
  - soru:: MOT-BAS-165 işi yapıldı ama kapanmıyor: bulgunun gösterdiği satır doğru kod, değişmesi gerekmiyor; kapanış kuralı (K-0202) ise satır değişmeden kapatmıyor. Ne yapalım?
  - secenek:: Kapı düzelsin: 'bulgu yanlıştı, düzeltme başka dosyada ve testli' durumu kapanabilsin
  - secenek:: Yalnız bu bulgu sorgu kaydından elle kapatılsın, kural aynı kalsın
  - secenek:: Madde iptal edilsin, paket düzeltmesi commit'te kalsın
  - oneri:: Kapı düzelsin: 'bulgu yanlıştı, düzeltme başka dosyada ve testli' durumu kapanabilsin
  - karar:: K-0425
  - kanit:: bulgu yanlış; paket bayat bulguyu artık almıyor, kapı K-0425'e göre düzeldi. dosya: motor/yolharitasi/sorgu_paket.py, dosya: motor/yolharitasi/sorgu_uygula.py, dosya: tests/test_sorgu_paket_bayat_165.py, test 157/157
- [x] **167** Güvenlik taraması *_env, *_sha256 ve sabit kolonlu/noqa SQL satırlarını dışlasın [id:: mot-bas-167] ^mot-bas-167
  - kabul:: backend.py güvenlik tarayıcısı *_env ve *_sha256 atamalarını, # noqa: S608 satırlarını ve sabit kolonlu ? SQL sorgularını yanlış alarm olarak raporlamaz; test
  - boyut:: S
  - efor:: opus-high
  - oncelik:: P2
  - dosyalar:: motor/yolharitasi/backend.py,motor/yolharitasi/guvenlik.py,tests/test_guvenlik_tara.py
  - kaynak:: 01-VAREZ-MOTORU:UI-SRC-6c
  - sade:: Güvenlik taraması ortam adı, özet ve güvenli sorguları yanlış alarm saymasın.
  - kanit:: commit 8e4d2dff / test 91/91 (test_guvenlik_* 65/65, test_backend+test_sorgu_kalici 26/26)
