---
tur: alan
kategori: "[[Eklenti]]"
kod: EKL-KUR
efor: opus-high
---
# Eklenti ve kurulum

Amaç: Claude Code eklentisi, /yh, kancalar, projeme kur (§12, §22; Y4).

- [x] **1** Y4 Eklenti + /yh + yh-kur + keşif [id:: ekl-kur-1] [dependsOn:: mot-gor-1a, mot-gor-1b, mot-gor-1c, mot-gor-1d, mot-gor-1e, mot-gor-1f] ^ekl-kur-1
  - kabul:: §16 Y4 kabul sütunu
  - [x] **1a** skills/yh/SKILL.md + reference/ (bicim, siralama, beyin, devir, dosya, fikir) [id:: ekl-kur-1a] ^ekl-kur-1a
    - kanit:: test 107/107; test_eklenti.EklentiDosyalariTesti (SKILL ≤ 6 KB, 6 reference, 16 niyet)
    - sade:: Yetenek kuralları ve yardımcı belgeler eklentiye konur.
  - [x] **1b** commands/yh.md (+ /yh-agir denemesi: model ön bilgisi) [id:: ekl-kur-1b] ^ekl-kur-1b
    - kanit:: test 107/107; test_eklenti.test_skill_ve_komutlar (/yh, /yh-agir model: opus)
    - sade:: Kullanıcı komutu, her oturumda tek kelimeyle işi başlatır.
  - [x] **1c** Kancalar: SessionStart 3 satır imleç; Stop kapatılmamış iş + bağlam tahmini [id:: ekl-kur-1c] ^ekl-kur-1c
    - kanit:: test 107/107; test_eklenti.KancaTesti (SessionStart ≤ 3 satır, Stop bağlam %)
    - sade:: Oturum açılırken kısa özet çıkar, kapanırken açık iş uyarılır.
  - [x] **1d** `yh saglik` (§14) + `yh uyarla` [id:: ekl-kur-1d] ^ekl-kur-1d
    - kanit:: test 107/107; test_eklenti.SaglikTesti (saglik + uyarla CLAUDE.md'ye dokunmaz)
    - sade:: Proje sağlığı denetlenir ve eski kayıtlar yeni biçime uyarlanır.
  - [x] **1e** skills/yh-kur + `yh kur --kesif` (salt okuma, önbellek kullanıcı klasöründe) [id:: ekl-kur-1e] ^ekl-kur-1e
    - kabul:: keşif ikinci projeye hiçbir dosya yazmadı
    - kanit:: test 107/107; test_eklenti.KesifTesti; ölçüm: ikinci proje keşfi 3,6 sn, git status aynı, özet 2793 bayt
    - sade:: Kurulum projeyi yalnız okuyarak tanır, hiçbir şeyi değiştirmez.
  - [x] **1f** Keşif katmanı: kod haritası (graphify / stdlib), sıcak noktalar, taban, `etki` niyeti [id:: ekl-kur-1f] ^ekl-kur-1f
    - kanit:: test 107/107; test_eklenti (kod haritası karmalı, etki, taban --onay)
    - sade:: Koddaki sıcak noktalar ve bağlantılar çıkarılıp işe yarar bilgi verilir.
  - [x] **1g** .claude-plugin/plugin.json + kişinin kurulumu (`/plugin marketplace add`, `/plugin install`) [id:: ekl-kur-1g] ^ekl-kur-1g
    - kisi:: el
    - kanit:: kişi: kullanıcı düzeyi kurulum onayı 2026-11-26; dosya: kur_kullanici.py
    - sade:: Eklenti paketi hazırlanır, kişi iki komutla kurabilir.
  - [x] **1h** İki gerçek oturum `/yh` ile madde kapattı [id:: ekl-kur-1h] ^ekl-kur-1h
    - kisi:: el
    - soru:: EKL-KUR-1h kişi onayı bekliyor (kapı: kişi (el)); verilirse maddeye `onay:: kisi` yazılır
    - sorun:: [[S-0004 EKL-KUR-1h kişi onayı bekliyor (kapı kişi (el)); v]]
    - karar:: [[K-0028 Kişi onayı bekliyor — İki gerçek oturum, komutla bir iş bitirerek]]
    - kanit:: kişi: 2026-11-26 iki gerçek oturumda /yh (yh-fikir, yh-kos) ile madde kapandı
    - sade:: İki gerçek oturum, komutla bir iş bitirerek sistemi sınar.
  - [x] **1i** /yh boş = devam, /yh <not> = önceki çıktıya ek, /yh-fikir <not> = soru turu + yerleştir [id:: ekl-kur-1i] ^ekl-kur-1i
    - kabul:: komut dosyaları + süzgeç --konu fikir (maddesiz SOR) + test
    - dosyalar:: commands/yh.md, commands/yh-fikir.md, motor/yolharitasi/suzgec.py
    - kaynak:: kisi
    - kanit:: test 117 koşu: 116 OK + test_kendi_haritasi (son Biten kanıtı kişi: idi; bu kapanışla düzelir); test_suzgec.test_fikir_sorusu_maddesiz; ruff temiz; mypy temiz; dosya: commands/yh.md, commands/yh-fikir.md, ~/.claude/commands kuruldu
    - sade:: Komut boş verilince devam eder, not verilince ona göre davranır.
- [-] **2** Y8 Kademe 2–3 sürücüler (VS Code döngüsü, gece operatörü) + ikinci projenin DEV → fikir hattı [id:: ekl-kur-2] [dependsOn:: ekl-kur-1] ^ekl-kur-2
  - kisi:: karar
  - kabul:: ayrı onay
  - iptal:: gece operatörü MOT-KOS-10/11/12 ile bitti; ikinci projenin DEV kısmı yetenek reposuna girmez (kişi 2026-11-26)
- [x] **3** Çok proje / çok oturum: hangi kaldığımız yer (yer imi, seçim kuralı, ipucu, oturum başına [/], tam komut) [id:: ekl-kur-3] ^ekl-kur-3
  - kabul:: ikinci projede açılan yeni sohbet yol-haritasi'ndeki yarım işi görür; iki aday varsa gerekçeli tek öneri; iki oturum farklı alanda paralel
  - kaynak:: kisi
  - [x] **3a** Yer imi: devir kartı ~/.yolharitasi/yerimleri.jsonl'e de yazılır (proje, madde, oturum, zaman, commit'lenmemiş sayısı); kaldigimiz_yer bütün projeleri görür [id:: ekl-kur-3a] ^ekl-kur-3a
    - kanit:: test 132/132 (test_yerimi 3/3: öteki projedeki yarım iş kaldigimiz_yer + açılış kancasında, eski yer imi harita yeniden okunarak elenir, bozuk satır / eksik klasör); ruff + mypy temiz; ölçüm: ikinci proje açılış kancası 'diğer: yol-haritasi › EKL-KUR-3a' gösterdi, 0,4 sn; dosya: motor/yolharitasi/yerimi.py
    - sade:: Kaldığımız yer kaydedilir, başka projeden bakınca da bulunur.
  - [x] **3b** Seçim kuralı: commit'lenmemiş yarım iş > açılan projenin [/] işi > son devir > en çok iş açan; tek öneri + 'Diğer:' satırı [id:: ekl-kur-3b] ^ekl-kur-3b
    - kanit:: test 134/134 (tests/test_yerimi.py: sec() kural 1-4, tek Öneri + Diğer); commit'lenmemiş, commit yok
    - sade:: Hangi işle devam edileceği sıralı kurala göre tek öneriyle sunulur.
  - [x] **3c** İpucu: /yh <ID> | <proje> | <proje>:<ID> | <alan ya da kategori adı> seçimi doğrudan yapar [id:: ekl-kur-3c] ^ekl-kur-3c
    - kanit:: test 486/486 (tests/test_yerimi.py test_yh_girdisi_secimi_dogrudan_yapar: kimlik, yaprak olmayan kimlik, alan, kategori, proje, proje:ID --kok komutu, belirsiz proje, eşleşmeyen = ek not çıkış 3, cli sec --basla öteki haritada [/], kaldigimiz_yer İpucu satırı); ruff + mypy temiz; ölçüm: gerçek depoda yh sec EKL-KUR-3c / 'Eklenti ve kurulum' / Eklenti / yol-haritasi / ikinci proje doğru çözdü; dosya: motor/yolharitasi/yerimi.py coz, cli.py sec, beyin.py İpucu, commands/yh.md; commit'lenmemiş
    - sade:: Komuta iş, proje ya da alan adı yazılınca doğrudan oraya gidilir.
  - [x] **3d** Oturum başına tek [/]: [/] maddeye oturum kimliği; farklı alanda paralel, aynı alan / dosyada çakışma reddi; yalnız sahibi kapanmış iş devralınır [id:: ekl-kur-3d] ^ekl-kur-3d
    - kanit:: test 498/498 OK (yeni tests/test_sahiplik.py 12 test: oturum kimliği, oturum başına tek, farklı alan paralel, aynı alan/dosya reddi, kapanınca devral, --devral, SessionEnd); ruff temiz; mypy temiz; dogrula 0 hata. sahiplik.py + basla/kos/dogrula/kanca; SessionEnd kancası hooks.json + kur_kullanici (kullanıcı settings.json'a yeniden kurulumla girer)
    - sade:: Her oturum tek iş yürütür, aynı yere iki oturum yazamaz.
  - [x] **3e** Devir kartı 'Yaz' satırı tam komut: /yh <ID>, başka projede /yh <proje>:<ID> [id:: ekl-kur-3e] ^ekl-kur-3e
    - kanit:: test 500/500 (tests/test_devir.py test_yaz_tam_komut + AYNI/başka dizin; tests/test_yerimi.py test_devir_yaz_komutu_baska_projede_cozulur: kart Yaz '/yh öteki proje:BE-SES-2' coz ile aynı maddeye); ruff + mypy temiz; ölçüm: gerçek depoda yh devir --yazma Yaz /yh EKL-KUR-3e; dosya: motor/yolharitasi/devir.py kart(calisma), skills/yh/reference/devir.md, docs/TASARIM.md §9; commit'lenmemiş
    - sade:: Devir kartı, devam için yazılacak tam komutu gösterir.
- [x] **4** Kod haritası src düzeni: PYTHONPATH kökü altındaki paketlerin içe aktarmaları çözülmüyor (motor/yolharitasi ← tests kenarı yok); son ek eşleşmesi [id:: ekl-kur-4] ^ekl-kur-4
  - bulundu:: [[Başlangıç hattı 3 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-10a|MOT-BAS-10a]]
  - kanit:: test test_eklenti 26/26 (yeni test_kod_haritasi_src_duzeni: motor/<paket> PYTHONPATH kökü adıyla import (from yh import ayar, import yh.alt.is_, import yh), tests -> motor kenarı, göreli import, __init__.py'siz ad alanı son ek eşleşmesi (src/ad/alani/mod.py <- alani.mod), iki kökte aynı ad belirsiz: kenar yok, paketsiz betik/json.py std adı çalmaz, kökten tam ad bozulmadı); tam takım 501/501; mutasyon 1/1 yakalandı (eski tam-ad haritası); ruff check + format (kendi dosyaları) + mypy temiz; yh dogrula 0 hata; gerçek depoda kod haritası tests->motor 269 kenar (önce 0), cli.py 44 import; dosya: motor/yolharitasi/kesif.py (_py_ad_haritasi), tests/test_eklenti.py; commit yok
  - sade:: Kod haritası, paketler arası bağlantıları doğru çözecek biçimde düzeltilir.
- [x] **10** Çözüm: Skill önerisi: «ekl-kur» iş türü tekrarlıyor [id:: ekl-kur-10] ^ekl-kur-10
  - oncelik:: P2
  - sorun:: S-0089
  - soru:: ekl-kur skill dosyası yerine gelmedi (ilk soruda komut panelde görünmedi; 'Kopyaladım' dendi ama hedefte dosya yok). Bana kopyalama izni de verilmedi. PowerShell'de bu tek satırı çalıştır, son çıktı True olmalı: New-Item -ItemType Directory -Force 'C:\Projeler\yol-haritasi\.claude\skills\ekl-kur' | Out-Null; Copy-Item -Force 'C:\Users\USER\AppData\Local\Temp\yh-skill-ekl-kur\SKILL.md' 'C:\Projeler\yol-haritasi\.claude\skills\ekl-kur\SKILL.md'; Test-Path 'C:\Projeler\yol-haritasi\.claude\skills\ekl-kur\SKILL.md'; onaylıyor musun?
  - karar:: K-0331
  - secenek:: Çalıştırdım, True gördüm
  - secenek:: Önce taslağı okuyup düzelteyim
  - secenek:: Skill gereksiz, kopyalama
  - oneri:: Çalıştırdım, True gördüm
  - bulunan:: 1/1
  - kanit:: dosya: .claude/skills/ekl-kur/SKILL.md (6543 B, LF, CR=0) · dosya_geldi_mi True (taslakla aynı) · andığı 26 yol + işlevler (kur/beklenen/uyarla/kaldir/kurulu_uyarisi, kopyala_komutu/dosya_geldi_mi, kesif/kod_haritasi, kanca.main) + test sınıfları + 7 kanca olayı + CLI bayrakları (--kesif/--yarim/--kaldir/--guncelle/--ortam, kos onceki-test) + TASARIM §12/§22 denetlendi, hepsi var · test yok (yalnız belge) · commit sürücünün
New-Item -ItemType Directory -Force 'C:\Projeler\yol-haritasi\.claude\skills\ekl-kur' | Out-Null
Copy-Item -Force 'C:\Users\USER\AppData\Local\Temp\yh-skill-ekl-kur\SKILL.md' 'C:\Projeler\yol-haritasi\.claude\skills\ekl-kur\SKILL.md'
Test-Path 'C:\Projeler\yol-haritasi\.claude\skills\ekl-kur\SKILL.md'
  - karar:: K-0319
