---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (5. parça)

- [x] **26** kos kaydet yazma sınırı motorun kendi önbelleğini (.yolharitasi/onbellek/*.json) alt ajan yazması sayıyor; kapanmış maddeye TEKRAR (opus) veriyor [id:: mot-kos-26] ^mot-kos-26
  - boyut:: S
  - bulundu:: mot-kos-1i
  - kanit:: test 425/425, ruff+mypy temiz / dosya: motor/yolharitasi/kos.py (DENETIM_DISI'ye .yolharitasi/), tests/test_kos.py yeni test
- [x] **27** kos durum zincirde bağlamı ve madde ölçümünü okuyamıyor ('bağlam bilinmiyor', 'ölçülemedi'): %70 eşiği fiilen çalışmıyor [id:: mot-kos-27] ^mot-kos-27
  - boyut:: M
  - bulundu:: mot-kos-1i
  - kanit:: test 426/426, ruff+mypy temiz / dosya: motor/yolharitasi/devir.py (transcript_yolu: kök slug'ında yoksa oturum kimliğiyle ~/.claude*/projects/*/ ara), tests/test_kos.py yeni test. Not: bu oturumda bağlam %42 ve ölçüm okunuyordu; hata yalnız oturum başka kökte/hesapta açılınca (örnek proje) çıkıyordu
  - bulunan:: 1/1
- [x] **28** context-mode kancası alt ajan istemini değiştiriyor: blok isteme önceden konunca ilk çağrı geçiyor ama ana sohbete madde başına ~4 KB ekleniyor; reference/kos.md'ye yaz ya da kancayı alt ajanda kapat [id:: mot-kos-28] ^mot-kos-28
  - boyut:: S
  - bulundu:: mot-kos-1i
  - kanit:: test 426/426, ruff+mypy temiz / dosya: skills/yh/reference/kos.md (yeni bölüm: [ctx:atla] ilk satır, kalan ~4 KB maliyet, kanca kapatma kişiye ait); kos.py:1292 zaten [ctx:atla] ilk satır, testli (test_kos.py:197)
- [x] **29** kos sonraki --grupla N CLI bayrağı (cli.py) + kos.md ve yh-kos.md GRUP akış metni [id:: mot-kos-29] ^mot-kos-29
  - bulundu:: mot-kos-7
  - kanit:: test 427/427 OK (yeni KosGrupBayragiTesti), ruff+mypy temiz; dosya: motor/yolharitasi/cli.py, skills/yh/reference/kos.md, commands/yh-kos.md, tests/test_kos.py
- [x] **30** Tek zincir kilidi: sürücü ya da başka hesap zinciri sürerken kos sonraki DUR verir (iki hesap aynı işi yapmasın) [id:: mot-kos-30] ^mot-kos-30
  - boyut:: S
  - bulundu:: mot-kos-27
  - kanit:: test 59/59 OK (test_kos + bekci + kasa_temiz; yeni test_tek_zincir_kilidi); ruff+mypy temiz; canlı ölçüm: yaşayan sürücü pid 60892 varken kos sonraki 1 kez DUR verdi; dosya: motor/yolharitasi/kos.py
  - bulunan:: 1/1
- [x] **31** Aynı hesapta ikinci sohbet kilidi (oturum kimliği) + yazma kancası: zincir başka yerde sürerken Edit/Write reddedilir [id:: mot-kos-31] ^mot-kos-31
  - boyut:: S
  - efor:: sonnet-medium
  - bulundu:: mot-kos-30
  - kanit:: test 422/422 OK (test_dogrula hariç: sürücünün yarım MOT-KOS-16 işi, satır 73 sözdizimi); yeni test_ayni_hesapta_ikinci_sohbet_kilitli + test_yazma_kancasi; ölçüm: canlı kanca 1 deny (yaşayan pid), kayıt yokken 0 çıktı; ruff+mypy temiz; dosya: motor/yolharitasi/kanca.py
- [x] **8** Kişi yokken onay: context-mode Agent istemini değiştiriyor, auto mod ilk çağrıyı onaylamıyor. Yerel eklenti yaması ([ctx:atla]) eklenti güncellemesinde kaybolur; yh saglik denetlesin [id:: mot-kos-8] ^mot-kos-8
  - kabul:: saglik yamanın yokluğunu uyarı olarak bildirir; testli
  - dosyalar:: motor/yolharitasi/saglik.py
  - kanit:: saglik.ctx_yamasi(): context-mode routing.mjs'te [ctx:atla] yoksa uyarı; eklenti yoksa sessiz; saglik()e bağlı. test_eklenti.test_ctx_yamasi_denetimi; test 430/430, ruff+mypy temiz
- [x] **9** Bağlam ölçümü abartılı: Stop kancası transcript JSONL baytını (meta + kanca yükü dahil) bağlam sayıyor; ince orkestratör %86 görünüp erken DUR alıyor [id:: mot-kos-9] ^mot-kos-9
  - kabul:: ölçüm son assistant iletisinin usage (input + cache) tokenından; testli
  - dosyalar:: motor/yolharitasi/katman.py,motor/yolharitasi/kanca.py
  - bulundu:: [[Başlangıç hattı#^mot-bas-1m|MOT-BAS-1m]]
  - kanit:: test 2/2 tests.test_eklenti+test_kanca: bağlam son assistant usage'tan, 1.5MB transcript %10; ruff+mypy temiz
