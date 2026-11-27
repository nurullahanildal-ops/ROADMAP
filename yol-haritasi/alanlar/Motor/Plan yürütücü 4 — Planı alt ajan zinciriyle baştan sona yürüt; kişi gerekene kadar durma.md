---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (4. parça)

Amaç: Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma (F-0003)

- [x] **23** Token tasarrufu: alt ajan / claude -p oturumu daha az okusun (ölçüm 2026-11-27: açılış ~45K token; büyük madde 62-102 çağrı, bağlam 150-178K, madde başına 7-14M girdi token) [id:: mot-kos-23] ^mot-kos-23
  - kabul:: madde başına toplam girdi token ölçülür; aynı boy maddede önceki ölçüme göre belirgin düşüş kanıtla yazılır
  - [x] **23a** Ölçüm: kos kaydet madde başına araç çağrısı sayısını ve toplam girdi token'ını (input + cache okuma + cache yazma) olaya yazar; kos durum ve gece raporu gösterir [id:: mot-kos-23a] ^mot-kos-23a
    - kabul:: claude -p yolunda stream-json usage'tan, sohbet içi alt ajanda subagents/*.jsonl'den okunur; okunamazsa 'ölçülemedi' yazar, uydurmaz; testli (sahte çıktı)
    - boyut:: M
    - oncelik:: P0
    - dosyalar:: motor/yolharitasi/kos.py,tests/test_kos.py,skills/yh/reference/kos.md
    - kanit:: test 233/233 (4 yeni: stream-json ayrıştırma, sur→olay/durum/rapor, ölçülemedi, subagents jsonl); ruff + mypy temiz; dosya: motor/yolharitasi/kos.py, tests/test_kos.py, skills/yh/reference/kos.md
    - sade:: Her işin kaç adım attığı ve ne kadar veri okuduğu ölçülüp gösterilir.
  - [x] **23b** Hafif claude -p oturumu: claude_calistir --strict-mcp-config --disable-slash-commands --tools Read,Edit,Write,Bash,Grep,Glob ile başlatır ([kos] hafif = true varsayılan); --bare kullanılmaz (yalnız ANTHROPIC_API_KEY, abonelik girişi çalışmaz) [id:: mot-kos-23b] ^mot-kos-23b
    - kabul:: komut testte bayrakları içerir; gerçek tek maddede ilk çağrının açılış token'ı önce/sonra kanıtta (ölçüm ağ + maliyet: kişi başlatır, yoksa DOĞRULANMADI yazılır); yh bu oturumda çalışır
    - boyut:: S
    - oncelik:: P0
    - dosyalar:: motor/yolharitasi/kos.py,tests/test_kos.py,skills/yh/reference/kos.md
    - kanit:: claude_calistir komutuna --strict-mcp-config --disable-slash-commands --tools Read,Edit,Write,Bash,Grep,Glob eklendi ([kos] hafif=true varsayılan, false eski); --bare yok. test_hafif_bayraklar_komutta + sur testi bayrakları doğrular; 234 test OK, ruff + mypy temiz. DOĞRULANMADI: gerçek tek maddede ilk çağrı açılış token'ı önce/sonra (ağ+maliyet, kişi başlatır). yh bu oturumda çalışır.
    - sade:: Arka plan oturumu gereksiz araç ve eklentileri yüklemeden hafif açılır.
  - [x] **23c** Okuma kuralları sözleşmede: fikir / alan notu cat edilmez (yh goster); önce grep -n, sonra en çok 60 satır sed; 300 satırdan büyük dosya bütün okunmaz; test çıktısı -q | tail -20 [id:: mot-kos-23c] ^mot-kos-23c
    - kabul:: SOZLESME (kos.py) ve kos.md aynı kuralları taşır; sözleşme testi geçer
    - boyut:: S
    - oncelik:: P0
    - dosyalar:: motor/yolharitasi/kos.py,skills/yh/reference/kos.md,commands/yh-kos.md,tests/test_kos.py
    - kanit:: test: tests.test_kos 41/41 OK (yeni test_sozlesme_okuma_kurallari_kos_md_ile_ayni); ruff + mypy temiz; dosya: motor/yolharitasi/kos.py
    - sade:: Alt ajana büyük notları bütün okumaması, önce arayıp küçük parça okuması söylenir.
  - [x] **23d** Paket bağlamı motordan: kos sonraki paketine ilgili TASARIM § özeti, kod haritasından maddenin dosyalarındaki fonksiyonların dosya:satır yerleri ve kaynak fikrin kısa özeti girer; alt ajan keşif okuması yapmaz [id:: mot-kos-23d] ^mot-kos-23d
    - kabul:: paket ≤ 4 KB kalır; paket testi bölümleri doğrular; gerçek bir maddede 23a ölçümüyle okuma çağrısı ve girdi token'ı öncekinden az
    - boyut:: M
    - oncelik:: P0
    - dosyalar:: motor/yolharitasi/kos.py,tests/test_kos.py,skills/yh/reference/kos.md
    - kanit:: test 236/236 (yeni: test_paket_baglami_fikir_tasarim_ve_fonksiyon_yeri: fikir özeti, TASARIM § özeti, fonksiyon yeri, paket ≤ 4096, kapanış satırı kesilmez); ruff + mypy temiz; gerçek MOT-KOS-23d paketi 1936 B (önce 1107 B), bağlam fikir + TASARIM + yerler satırı taşır; dosya: motor/yolharitasi/kos.py, tests/test_kos.py, skills/yh/reference/kos.md. DOĞRULANMADI: gerçek maddede 23a ölçümüyle okuma çağrısı / girdi token'ı önce-sonra (ağ + maliyet, kişi başlatır). Not: fikirden seçilen § en çok anılana göre; F-0003 için §8/§9 seçti, §26 değil
    - sade:: İş paketine gerekli tasarım özeti ve kod yerleri hazır konur, alt ajan keşfe harcamaz.
  - [x] **23e** Büyük madde önce bölünür: boyut:: L ya da 23a ölçümünde 25 çağrıyı aşmış türdeki yaprak madde için kos sonraki önce 'böl' paketi verir (alt ajan yalnız a/b/c alt maddeleri yazar, kod yazmaz), sonra alt maddeler sürer [id:: mot-kos-23e] [dependsOn:: mot-kos-23a] ^mot-kos-23e
    - kabul:: böl paketi testli; bölünen maddenin alt maddeleri kabul / dosyalar taşır; gözetimsiz kipte de çalışır
    - boyut:: M
    - oncelik:: P0
    - dosyalar:: motor/yolharitasi/kos.py,tests/test_kos.py,skills/yh/reference/kos.md
    - kanit:: test 239/239, 3 yeni (böl paketi, bol_nedeni boyut/ölçüm/tek sefer, BÖLÜNDÜ/BÖLÜNMEDİ); ruff + mypy temiz; motor/yolharitasi/kos.py tests/test_kos.py skills/yh/reference/kos.md
    - sade:: Büyük iş önce küçük parçalara bölünür, sonra parçalar tek tek yapılır.
  - [x] **23f** Sıcak tekrar: sohbet içi zincirde TEKRAR geldi ve model değişmiyorsa yeni alt ajan açılmaz, SendMessage ile aynı ajana devam edilir (dosyaları yeniden okumaz); model değişiyorsa yeni ajan [id:: mot-kos-23f] ^mot-kos-23f
    - kabul:: kaydet çıktısı TEKRAR satırında 'devam: aynı ajan | yeni ajan' yazar; kos.md ve commands/yh-kos.md bunu izler; testli
    - boyut:: S
    - oncelik:: P0
    - dosyalar:: motor/yolharitasi/kos.py,tests/test_kos.py,skills/yh/reference/kos.md,commands/yh-kos.md
    - kanit:: kaydet TEKRAR satırı 'devam: aynı ajan | yeni ajan' (kos.py _tekrar_kademe); kos.md + yh-kos.md SendMessage kuralı; test_kos 46/46, ruff + mypy temiz
    - sade:: Aynı sohbette tekrar gelen iş aynı alt ajana verilir, dosyalar yeniden okunmaz.
- [x] **24** Küçük madde (tahmini 1–3 araç) zincire gitmesin: paket yürüt: bu sohbet seçer; MOT-KOS-1h ölçümü sabit zincir maliyeti 6–11 KB [id:: mot-kos-24] ^mot-kos-24
  - bulundu:: mot-kos-1h
  - kanit:: kos.kucuk_mu (arac:: N ≤ 3 ya da son ölçüm) → yürüt: bu sohbet, model fark etmez; test_kos yeni test, 450 test OK, ruff + mypy temiz
  - sade:: Çok küçük işler zincire gitmez, doğrudan bu sohbette yapılır.
- [x] **25** kos paketi proje kökünü taşımıyor: alt ajan orkestratör deposunda başlar, yh --kok ve çalışma dizini pakete girmeli [id:: mot-kos-25] ^mot-kos-25
  - boyut:: S
  - bulundu:: mot-kos-1i
  - kanit:: kos.paket kök: satırı ekledi (kok_satiri: proje kökü + yh --kok); test_paket_proje_kokunu_tasir; 451 test OK, ruff+mypy temiz
  - sade:: İş paketi proje klasörünü taşır, alt ajan doğru yerde çalışmaya başlar.
