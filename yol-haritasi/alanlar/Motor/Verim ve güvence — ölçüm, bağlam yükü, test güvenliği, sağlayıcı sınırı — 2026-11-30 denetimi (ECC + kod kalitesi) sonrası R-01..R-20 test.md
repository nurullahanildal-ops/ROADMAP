---
tur: alan
kategori: "[[Motor]]"
kod: MOT-VRM
efor: sonnet-medium
---
# Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı

Amaç: 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20: test çalışma ağacını değiştirmesin, token ölçümü ayrışsın, gereksiz bağlam yükü azalsın, sağlayıcı sınırı incelsin; kararlar K-0174..K-0181.

- [x] **1** Aşama 0 — güvenli başlangıç ve test izolasyonu (R-10) [id:: mot-vrm-1] ^mot-vrm-1
  - kabul:: testler izlenen görsellere ve izlenen dosyalara yazmıyor; geçici çıktı test alanında; tam takım sonrası git status değişmiyor; önceki kullanıcı değişiklikleri korunuyor
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P0
  - kaynak:: [[K-0181 Denetim K8 test ekran görüntüleri nasıl tutulsun]]
  - sade:: Testler çalışınca projedeki dosyalar değişmesin; kullanıcının işi korunsun.
  - [x] **1a** Ekran testi PNG'leri geçici dizine yazsın (R-10a) [id:: mot-vrm-1a] ^mot-vrm-1a
    - kabul:: test_harita_ekran PNG'yi tempfile altına yazar; yol-haritasi/_durum/ekran/ testte salt okunur; yeni test bunu doğrular
    - boyut:: S
    - efor:: sonnet-medium
    - dosyalar:: tests/test_harita_ekran.py
    - sade:: Harita ekran görüntüsü testi depodaki referans resimleri artık değiştirmez.
    - kanit:: test 4/4 (tests.test_harita_ekran) · ölçüm: 2 referans PNG sha256 karması test öncesi ve sonrası eşit, git status ekran/ temiz · dosya: tests/test_harita_ekran.py
  - [x] **1b** Tam takım sonrası çalışma ağacı değişmesin: depoya yazan testleri bul (R-10b) [id:: mot-vrm-1b] [dependsOn:: mot-vrm-1a] ^mot-vrm-1b
    - kabul:: tam takım öncesi/sonrası git status ve izlenen dosya karmaları aynı; depoya yazan her test geçici alana alınır ya da sorun açılır
    - boyut:: M
    - efor:: sonnet-medium
    - dosyalar:: .github/workflows/ci.yml
    - sade:: Bütün testler koşunca projede hiçbir dosya değişmez; değiştiren test bulunup düzeltilir.
    - kanit:: test 1520/1520 tam takım (332 sn) · ölçüm: depo 785 dosya sha256 test öncesi = sonrası, değişen 0 yeni 0 silinen 0 · dosya: .github/workflows/ci.yml (CI adımı; push olmadığı için GitHub'da henüz koşmadı)
- [ ] **2** Aşama 1 — ölçüm altyapısı ve token verisi (R-01, R-17, R-02; R-08 ertelendi) [id:: mot-vrm-2] [dependsOn:: mot-vrm-1] ^mot-vrm-2
  - kabul:: ölçüm alanları doğru ayrışıyor; eski kayıtlar bozulmuyor; token iki kez sayılmıyor; model ve efor kaydediliyor; paket isabeti ölçülebiliyor; benchmark protokolü hazır
  - boyut:: L
  - efor:: opus-high
  - oncelik:: P1
  - kaynak:: [[K-0179 Denetim K6 görev başına token tavanı ne olsun]]
  - sade:: Her işin harcadığı token parça parça ve doğru ölçülür.
  - [x] **2a** Madde ölçümü ayrışsın: input, cache okuma, cache yazma, çıktı, model, efor, deneme, süre, sonuç (R-01) [id:: mot-vrm-2a] ^mot-vrm-2a
    - kabul:: stream-json result.usage ve asistan iletisi usage alanları ayrı toplanır; ileti kimliğiyle tekil, result varken çifte sayım yok; kos_kaydet / kos_deneme olayına ek alanlar; eski olaylar (yalnız token/arac) okunur, olcum_metni çalışır; testli
    - boyut:: M
    - efor:: opus-high
    - dosyalar:: motor/yolharitasi/kos.py, tests/test_kos_olcum.py
    - sade:: Ucuz önbellek okuması pahalı yeni girdiyle karışmadan ölçülür.
    - kanit:: test 299/299 (kos, ara, bitis, istek, gece, rapor, sonu, yapilanlar, bekci, ikinci, devir, kanca modülleri; yeni tests/test_kos_olcum.py 9 test) · ruff temiz · mypy 109 dosya temiz · ölçüm: gerçek alt ajan kaydı alan şekli doğrulandı (input / cache_creation / cache_read / output; cache_creation alt sözlüğü sayılmaz) · dosya: motor/yolharitasi/kos.py
  - [x] **2b** Paket isabeti: pakette önerilen dosyalar ile oturumda gerçekten okunanlar karşılaştırılsın (R-17) [id:: mot-vrm-2b] ^mot-vrm-2b
    - kabul:: paketin dosyalar / yerler yolları çıkarılır; kayıttaki Read / Grep / Glob yolları çıkarılır; isabet = kesişim / önerilen, fazla = okunan - önerilen; olaya yazılır; testli
    - boyut:: M
    - efor:: opus-high
    - dosyalar:: motor/yolharitasi/kos.py, tests/test_kos_isabet.py
    - sade:: İşe verilen dosya listesinin ne kadarı işe yaradı, ne eksikti ölçülür.
    - kanit:: test 271/271 (kos*, ara, bitis, istek, gece, rapor, sonu, yapilanlar, ikinci, devir; yeni tests/test_kos_isabet.py 4 test) · ruff temiz · mypy 109 dosya temiz · ölçüm: gerçek 6 alt ajan kaydında okunan depo dosyası 0-21, taze girdi 28-36 / cache okuma 0,1-1,4 milyon token · dosya: motor/yolharitasi/kos.py
  - [x] **2c** A/B benchmark protokolü ve ölçüm özeti; koşu kişi onaylı (R-02) [id:: mot-vrm-2c] [dependsOn:: mot-vrm-2a, mot-vrm-2b] ^mot-vrm-2c
    - kabul:: protokol TASARIM'da (K-0177: yeni belge yok): 10-20 kapanmış madde, aynı commit, ayrı worktree, aynı model/efor, kol başına en az 3 tekrar, medyan + IQR, başarı oranı farklıysa kıyas geçersiz; ölçülmüş olaylardan özet; pahalı koşu başlatılmaz
    - boyut:: M
    - efor:: opus-high
    - dosyalar:: docs/TASARIM.md, motor/yolharitasi/kos.py, motor/yolharitasi/cli.py, tests/test_kos_olcum_ozet.py
    - sade:: İki çalışma yolu aynı işlerde karşılaştırılır; sonuç ölçülünce söylenir.
    - kanit:: test 195/195 (kos*, cli, komut, eklenti; yeni tests/test_kos_olcum_ozet.py 3 test) · ruff temiz · mypy 109 dosya temiz · ölçüm: yh kos olcum gerçek günlükte 387 eski olay, token medyanı 509589 (Q1-Q3 260224-941154) · dosya: docs/TASARIM.md (§26.1 protokol; pahalı A/B koşusu başlatılmadı, kişi onayı bekler)
  - [ ] **2d** Madde başına token tavanı (K-0179: ölçümden sonra) [id:: mot-vrm-2d] [dependsOn:: mot-vrm-2c] ^mot-vrm-2d
    - kabul:: eşik değeri ve eylemi (uyar / teşhis / dur) kişi kararıyla; ölçüm verisi olmadan uygulanmaz
    - boyut:: S
    - efor:: sonnet-medium
    - oncelik:: P3
    - kisi:: karar
    - dosyalar:: motor/yolharitasi/kos.py
    - sade:: Çok pahalı işler erken yakalanır; eşik ölçümden sonra kişiyle konur.
- [ ] **3** Aşama 2 — gereksiz başlangıç bağlamını azaltma (R-03, R-04) [id:: mot-vrm-3] [dependsOn:: mot-vrm-1, mot-vrm-2a] ^mot-vrm-3
  - kabul:: normal /yh-kos kullanımında kos.md yüklenmiyor; DUR / hata dalı doğru referansı yüklüyor; hat aşama bölümü tek başına veriliyor; görev akışı ve testler korunuyor; yüzde iddiası benchmarktan önce yok
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P2
  - sade:: Sıradan bir komut için büyük talimat dosyaları yüklenmez.
  - [ ] **3a** /yh-kos kendi kendine yetsin; kos.md yalnız DUR / hata dalında (R-03) [id:: mot-vrm-3a] ^mot-vrm-3a
    - kabul:: varsayılan ve gece dalı yalnız devret komutu + çıktı kuralıyla çalışır; kos.md yalnız DUR / hata / ikinci ajan dalında anılır; test komut metninde koşulsuz kos.md okuma talimatı olmadığını denetler
    - boyut:: S
    - efor:: sonnet-medium
    - dosyalar:: commands/yh-kos.md, commands/yh-gece.md, tests/test_komut_yuku.py
    - sade:: Koşu komutu yalnız gereken talimatı taşır; büyük dosya ancak sorun çıkınca okunur.
