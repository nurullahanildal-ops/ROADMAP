---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (2. parça)

Amaç: Fikirden soy ağacına: kod yazılmadan önceki her adım sırayla sorularak kurulur; plan bitince kod (F-0001)

- [ ] **2** Yarım proje hattı: koddan çıkar, yalnız boşluğu sor, dal başına kod kapısı (K-0006) [id:: mot-bas-2] ^mot-bas-2
  - kabul:: quest3_kask üzerinde 1..9 adım; sorulan soru sayısı yeni projeden az; ilk devir kaldığımız yerden
  - kaynak:: [[F-0001 Başlangıç hattı fikirden soy ağacına, plan bitince]]
  - [x] **2a** Önce bak, dokunma: keşif (§22.2) + son commit, açık dal, commit'lenmemiş iş, STATE/JOURNAL notları + anlık görüntü [id:: mot-bas-2a] ^mot-bas-2a
    - kanit:: test 276/276 (yeni test_bak 3/3: projeye yazmaz + git status aynı, son commit / geçerli dal, açık dal önde-geride, geçerli dalla aynı dal birleşmiş/boş, commit'lenmemiş durum kodlu sayım, Türkçe yol kaçışsız, STATE/JOURNAL başlık + son kayıt, gizli dosya içeriği okunmaz / anlıkta yalnız boyut, ilk anlık korunur + fark satırları, git yoksa kırılmaz); mutasyon 5/5 yakalandı (anlık ezme, quotePath, gizli karma, geçerli dal, son kayıt); ruff check + format temiz; mypy temiz; yh dogrula 0 hata; yeni komut yh kur --kesif --yarim; dosya: motor/yolharitasi/bak.py, dosya: motor/yolharitasi/cli.py, dosya: tests/test_bak.py, dosya: docs/TASARIM.md, dosya: skills/yh/reference/hat.md, dosya: skills/yh-kur/SKILL.md; commit yok
  - [x] **2b** Amacı geri çıkar: README / commit / notlardan tek cümle, kişi doğrular; istenen ↔ yapılmış farkı (sapma listesi) [id:: mot-bas-2b] ^mot-bas-2b
    - kanit:: test 282/282 (yeni test_amac 6/6: açık Amaç: satırı dosya başına ilki + kod bloğu örneği atlanır, README rozet atlanır + paragraf tek cümle, README + pyproject aynı anlam birleşir puan toplanır, genel ilk commit aday olmaz, gizli .env / gizli adlı plan dosyası okunmaz; sapma: README istek başlığı dışı madde sayılmaz, iz yok / [x] izsiz / açık izli (commit konusu) / istenmemiş kod klasörü, 3+ kökte tek kök iz değil, git yoksa iz dosya yolundan; projeye yazmaz + git status aynı; kesif --yarim amaç adayı + sapma satırı; yh yarim amac --sor madde [?] konu amac öneri, yh cevap --konu amac sonra Doğrulanmış + yeniden sorulmaz + mimari.amac kararı okur, kasa yolu iz sayılmaz, --dugum yoksa hata); mutasyon 7/7 yakalandı (kod bloğu, birleşme, gizli, iz eşiği, kasa hariç, doğrulanmış, başlık dışı); ruff check + format temiz; mypy temiz; yh dogrula 0 hata; yeni komut yh yarim amac [--sor --dugum ID]; dosya: motor/yolharitasi/amac.py, dosya: motor/yolharitasi/mimari.py, dosya: motor/yolharitasi/bak.py, dosya: motor/yolharitasi/cli.py, dosya: tests/test_amac.py, dosya: docs/TASARIM.md, dosya: skills/yh/reference/hat.md, dosya: skills/yh-kur/SKILL.md; commit yok
  - [x] **2c** Taban: build + test kişi onayıyla bir kez; kırmızılar ilk sorun kayıtları [id:: mot-bas-2c] ^mot-bas-2c
    - kanit:: test 288/288 (yeni test_taban 6/6: onaysız komut çalışmaz + yalnız liste + sunucu komutu girmez, --uygula tabansız / dugumsuz hata; onayla bir kez: build → test → lint sırası, unittest FAIL/ERROR adları + test dosyası + FAILED özeti, lint yol ve satır; kırık komut başına sorun 2/2 etiket taban + önceden var, ham çıktı nota girmez, düğüm [!], P0 çözüm bulundu + dosyalar + ice taban:, sorun kimliği tabana; ikinci çağrı çalışmaz + 0 yeni sorun, --yeniden çalışır + aynı sorun kimliği; temiz taban sorun açmaz; ayrıştırıcı unittest 3.11/eski, pytest, jest, mypy var olmayan yol sayılmaz; tarif eşleme typecheck→tip derle→build start yok; CLI yarim taban + eski yh taban bir kez + etki önceden kırık); mutasyon 7/8 yakalandı (bir kez, onay, çift sorun, sorun kimliği, pytest deseni, yol var mı, derle önce; sunucu süzgeci eşdeğer: çift koruma); ruff check + format temiz; mypy temiz; yh dogrula 0 hata (1 uyarı önceden var: Başlangıç hattı.md 10 KB); bu depoda yalnız liste kipi denendi, gerçek taban kişi onayı bekler; yeni komut yh yarim taban [--onay --yeniden --uygula --dugum ID --alan KOD]; dosya: motor/yolharitasi/taban.py, dosya: motor/yolharitasi/kesif.py, dosya: motor/yolharitasi/cli.py, dosya: tests/test_taban.py, dosya: docs/TASARIM.md, dosya: skills/yh/reference/hat.md, dosya: skills/yh-kur/SKILL.md; commit yok
  - [x] **2d** Var olanı ağaca dök: klasör / manifestten ana dallar, biten tek satır, açık yaprak; koddan okunan kararlar 'verilmiş karar' (sorulmaz) [id:: mot-bas-2d] ^mot-bas-2d
    - kanit:: test 200/200 (yeni test_yarim 2/2: taslak dallar = manifest + kod klasörü + kök, dal başına biten tek satır kanıt commit, commit'lenmemiş / git dalı / TODO yaprak, tırnak içi TODO sayılmaz, tek [/] kuralı, verilmiş karar dil/altyapi/test/lisans; uygula yazar, yeniden çalışınca 0 ekler, kişinin dil kararına dokunmaz, süzgeç altyapi CEVAP React kaynak kod, dogrula 0 hata); mutasyon 5/5 yakalandı (tek [/], tırnak denetimi, kişi kararı ezme, çift ekleme, biten satır); ruff check + format temiz; mypy temiz; yh dogrula 0 hata; yeni komut yh yarim agac [--uygula]; dosya: motor/yolharitasi/yarim.py, dosya: motor/yolharitasi/cli.py, dosya: tests/test_yarim.py, dosya: docs/TASARIM.md, dosya: skills/yh/reference/hat.md; commit yok
  - [x] **2e** Boşluk analizi: başlangıç hattı aşamalarıyla karşılaştır, yalnız eksikleri sor; çelişen öneride varsayılan mevcut karar + değişim maliyeti [id:: mot-bas-2e] [dependsOn:: mot-bas-10] ^mot-bas-2e
    - kanit:: test 295/295 (yeni test_bosluk 7/7: şablonun 12 aşaması sırayla var/kısmen/eksik/sonra, koddan dil + arayüzsüz tasarım sorulmaz, skill Claude'un işi soru değil, yalnız kişi gereken 3 soru (amac README önerili, kararlar ilk eksik konu altyapi, hesap); amac/altyapi/hesap kararı varsa 0 soru; çelişki varsayılan mevcut + maliyet: tarif pytest ↔ şablon unittest 2 test dosyası, uvx ruff ↔ ruff çelişki değil, test/ ↔ tests/ 2 dosya taşınır, çelişki sorulmaz; --sor düğüm altında çocuk [?] + ice bosluk:, yeniden açmaz, konusuz aynı soru kararı CEVAP madde açmaz, bitmiş düğüm / dugumsuz hata; salt okuma git status + harita aynı); mutasyon 5/6 yakalandı (araç sarıcı, ice yineleme, önceki karar, koddan karar; durum var→kısmen güvenlik ağı eşdeğer); yh yarim göster kipi artık görünüm üretmez; ruff check + format temiz; mypy temiz; yh dogrula 0 hata (2 uyarı önceden var: alan notu 8 KB); bu depoda çıktı 3 soru + 1 çelişki (src ↔ motor/ eklenti/ hooks/); yeni komut yh yarim bosluk [--sor --dugum ID]; dosya: motor/yolharitasi/bosluk.py, dosya: motor/yolharitasi/cli.py, dosya: tests/test_bosluk.py, dosya: docs/TASARIM.md, dosya: skills/yh/reference/hat.md, dosya: skills/yh-kur/SKILL.md; commit yok
  - [ ] **2f** Yarım iş ayıklama: açık dal / TODO / yarım madde için bitir · dondur · at önerisi, tek turda; eski bağımlılık ve borç sorun olur [id:: mot-bas-2f] ^mot-bas-2f
  - [ ] **2g** Yeni sıra: önce kırığı onar, sonra en çok iş açan yarımı bitir, en son yeni dallar [id:: mot-bas-2g] ^mot-bas-2g
  - [x] **2h** Dal başına kod kapısı: planı tam dalda kod sürer, eksik dalda bekler [id:: mot-bas-2h] ^mot-bas-2h
    - kanit:: test 135/135 (test_hat 7/7, yeni test_dal_basina_kapi: iki dal hattı, alan kodu eşleşmesi, çakışan/dalsız hat reddi, tam dal kod sürer / eksik dal bekler, imleç); ruff + format + mypy temiz; dosya: motor/yolharitasi/sira.py, motor/yolharitasi/hat.py, skills/yh/reference/hat.md; commit'lenmemiş
  - [ ] **2i** Uçtan uca deneme: quest3_kask (YAY-HER-1 ikinci proje), ilk devir kaldığımız yerden [id:: mot-bas-2i] ^mot-bas-2i
- [x] **3** Fazlı plan promptunu ayırma: faz = kilometre taşı, işler dallara, faz kapısı, kayıpsız kapsam [id:: mot-bas-3] ^mot-bas-3
  - kabul:: örnek fazlı promptlar (kişinin F-0001 notu, ikinci projenin R-091 faz listesi) kuru çalışmada doğru ayrılır; her cümle bir maddeye düşer (kapsam boş)
  - soru:: Fazlı plan promptunda fazlar haritaya nasıl girsin?
  - secenek:: faz = kilometre taşı, işler dallara
  - secenek:: her faz ayrı alan
  - secenek:: ayrı faz dosyası
  - oneri:: faz = kilometre taşı, işler dallara
  - karar:: K-0008
  - kanit:: test 129/129 (test_faz 6/6: zincir + başlıklı + tek satır ayırıcı, kuru çalışma yazmaz, kilometre + madde + faz kapısı, karşılıksız cümle ve boş dal reddi); ruff + format + mypy temiz; ölçüm: kişinin F-0001 notu 6 faz + önsöz / 10 cümle, ikinci projenin R-091 satırı F0-F9 10 faz / 11 cümle; dosya: motor/yolharitasi/faz.py
- [ ] **4** hat kur: kapanış aşamasındaki kisi:: onay yh dogrula uyarısı verir (karar | el | §8 bekler) [id:: mot-bas-4] ^mot-bas-4
  - bulundu:: mot-bas-1e
- [ ] **5** indirme aşaması erken kapanır: ilk kayıt kaydedilince başka kayıt yoksa aşama biter, sonra ekle reddedilir (kararlar gibi toplu kapanış) [id:: mot-bas-5] ^mot-bas-5
  - bulundu:: mot-bas-1f
- [ ] **6** hat skill: tek ortak sözcük (text, notes) ilgisiz skill'leri 0.33 ile eşler; İngilizce dur sözcüğü ve en az 2 kök eşiği [id:: mot-bas-6] ^mot-bas-6
  - bulundu:: mot-bas-1j
- [ ] **7** hat alan notu yeni projede hemen 8 KB sınırını aşar (dogrula uyarısı); hat maddeleri ayrı nota ya da kısa alanlar [id:: mot-bas-7] ^mot-bas-7
  - bulundu:: mot-bas-1j
- [ ] **8** amac_sorgusu soru + cevabı birleştirir: benzer kartı Amaç ve tasarım istemi okunaksız; yalnız cevaplar, ilki amaç [id:: mot-bas-8] ^mot-bas-8
  - bulundu:: mot-bas-1j
- [ ] **9** bitti [ ] iken yalnız plan kapısını denetler: kisi:: (karar / el) maddesi onaysız kapanır; kapı türüne göre karar [id:: mot-bas-9] ^mot-bas-9
  - bulundu:: mot-bas-1j
- [ ] **13** git.commitlenmemis Türkçe yolu sekizli kaçışla döndürüyor (core.quotePath): yarim / sahipsiz yanlış yol görür [id:: mot-bas-13] ^mot-bas-13
  - dosyalar:: motor/yolharitasi/git.py
  - bulundu:: mot-bas-2a
