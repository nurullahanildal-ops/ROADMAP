---
tur: alan
kategori: "[[Motor]]"
kod: MOT-CEK
---
# Çekirdek

Amaç: motorun çekirdeği (TASARIM §16 Y1).

- [x] **1** Y1 Motor çekirdeği: ayrıştırıcı, ağ + döngü, sıralama, imleç, basla / bitti / iptal / ekle, sorun akışı, init + yazilim şablonu, kapılar, biçim sürümü, olay günlüğü, dogrula, SIMDI.md [id:: mot-cek-1] ^mot-cek-1
  - kabul:: §16 Y1 kabul sütunu: testler (örnek kasa, Türkçe adlar), ruff + mypy temiz, LF, kendi haritasında dogrula temiz
  - dogrulama:: py -3.12 -m unittest discover -s tests -t .
  - kanit:: test 40/40; ruff + mypy temiz; LF; kendi haritasında dogrula temiz
- [x] **2** Ekleme denetimi: yh ekle yanlış değeri (ör. öncelik yuksek) yazmadan önce reddeder, doğru biçimi söyler [id:: mot-cek-2] ^mot-cek-2
  - kabul:: ekle ve oncelik geçersiz öncelik / boyut / efor / kisi değerinde hata verir, nota yazmaz; testli
  - boyut:: S
  - oncelik:: P2
  - dosyalar:: motor/yolharitasi/cli.py,motor/yolharitasi/islem.py
  - kanit:: test: tests.test_islem.test_gecersiz_alan_degeri_reddedilir_nota_yazilmaz + test_komut_yolu_gecersiz_degeri_yazmaz (yh ekle --oncelik yuksek, yh ayarla boyut XL / kisi ben çıkış 2 + doğru biçim iletisi; yh oncelik yuksek argparse reddi; not değişmez); cli ayarla da islem.alanlari_denetle'den geçer; tam takım 265 test OK (4 koşudan 1'inde tanımlanamayan 1 error, tekrarı temiz), ruff ve mypy temiz
  - sorun:: [[S-0020 yh kos yazma sınırı aşıldı (motoryolharitasidogrul]]
  - bulunan:: 2/2
- [x] **3** Alan notlarını böl: Başlangıç hattı (12 KB) ve Plan yürütücü (10 KB) ≤ 8 KB; kimlikler ve bağlar korunur [id:: mot-cek-3] ^mot-cek-3
  - kabul:: yh dogrula 0 uyarı; kimlik sayısı aynı
  - boyut:: S
  - soru:: Başlangıç hattı 1. madde (1a–1p alt maddeleriyle) tek başına 10 KB; ağaç bozulmadan 8 KB altına inmiyor. Plan yürütücü bölündü (7 KB + 3 parça), kimlikler korundu (197, kayıp yok). Nasıl sürelim?
  - secenek:: sınır istisnası: tek üst maddeli (bölünemez) alan notunda dogrula 8 KB uyarısı vermez (dogrula.py + saglik.py)
  - secenek:: 1k–1p'yi yeni üst madde olarak 2. parçaya taşı (kimlikler korunur, 1'in alt dalı olmaktan çıkar)
  - secenek:: 1a–1p'yi ayrı alana taşı (üst bağı kopar)
  - oneri:: sınır istisnası: tek üst maddeli (bölünemez) alan notunda dogrula 8 KB uyarısı vermez (dogrula.py + saglik.py)
  - karar:: [[K-0055 Başlangıç hattı 1. madde (1a–1p alt maddeleriyle)]]
  - bulunan:: 2/2
  - kanit:: test 485/485 OK, ruff+mypy temiz; kimlik 194=194; Plan yürütücü.md 9108→8015 B (mot-kos-8,9 → 5. parça); Başlangıç hattı.md K-0055 istisnası / dosya: motor/yolharitasi/bicim.py, motor/yolharitasi/dogrula.py, motor/yolharitasi/saglik.py, tests/test_dogrula.py
- [x] **4** test_devir.test_kendi_haritasi düşüyor: gerçek harita 'Biten' satırı 'kanıt (test|commit|ölçüm|kişi)' yerine 'kanıt eklenti/…' (dosya kanıtı) gösteriyor [id:: mot-cek-4] ^mot-cek-4
  - boyut:: S
  - bulundu:: [[Çekirdek#^mot-cek-2|MOT-CEK-2]]
  - kanit:: test 265/265: test_devir.test_kendi_haritasi artık gerçek haritanın son kanıt türüne bağlı değil (regex 'kanıt \S+'); ruff + mypy temiz
- [x] **5** Kanıtta başka depo commit'i: repo@sha biçimi (ör. RoadMapSkill@8b1326c, ikinci-proje@5f05105); şimdi her SHA yalnız bu depoda aranıyor [id:: mot-cek-5] ^mot-cek-5
  - bulundu:: [[Herkese açık sürüm 3#^yay-her-3|YAY-HER-3]]
  - kanit:: test 266/266; dosya: motor/yolharitasi/kanit.py; ruff+mypy temiz
- [x] **6** Okuma komutları başka projede durum yazmasın: saglik / sor kaldigimiz_yer imleç (basla) ve harita üretimi yapıyor; keşif ve okuma kipinde salt okuma [id:: mot-cek-6] ^mot-cek-6
  - bulundu:: [[Herkese açık sürüm 3#^yay-her-3|YAY-HER-3]]
  - kanit:: test 269/269; SaltOkumaTesti 3 yeni; ruff, mypy temiz
- [x] **7** Kararsız test avı: ilk koşuda 265 testten 1'i error verdi, tekrar koşularda temiz; hangi test olduğu yakalanmadı [id:: mot-cek-7] ^mot-cek-7
  - bulundu:: [[Çekirdek#^mot-cek-2|MOT-CEK-2]]
  - kanit:: test 271/271 (3 düz + 17 .tmp çalkalama altında OK; 1 çalkalamalı koşu errors=1, yakalanmadı: MOT-CEK-11). Sebep: test_devir.test_kendi_haritasi canlı _durum'u copytree ediyordu; kos'un kos_canli.json.<pid>.tmp dosyası kopyadan önce silinince shutil.Error (yarışta 300 kopyada 70). Düzeltme: tests/canli.py kasa_kopyala (.kilit/*.tmp atlar, kaybolanı yok sayar, PermissionError'da yeniden dener), jsonl_oku (yarım son satır); test_bekci, test_kasa_temiz aynı korumayı aldı; tests/test_canli.py yarış regresyonu (eski yöntemle error verir). ruff + mypy temiz
  - bulunan:: 2/2
- [x] **8** Başlangıç hattı 1. madde (alt maddeleriyle 10 KB) bölünemiyor: ya 1a–1p yh yeniden tasi ile ayrı alana (üst bağı kopar) ya sınır istisnası; kişi karar verir [id:: mot-cek-8] ^mot-cek-8
  - bulundu:: [[Çekirdek#^mot-cek-3|MOT-CEK-3]]
  - soru:: MOT-CEK-8: Başlangıç hattı 1. madde (alt maddeleriyle 10 KB) bölünemiyor. A) 1a–1p'yi 'yh yeniden tasi' ile ayrı alana taşı (üst bağı kopar). B) Sınır istisnası tanı (10 KB kalsın). Hangisi?
  - karar:: [[K-0056 MOT-CEK-8 Başlangıç hattı 1. madde (alt maddeleriy]]
  - kanit:: K-0056 kişi kararı B: sınır istisnası; bolunemez (bicim.py:158) dogrula/saglik'ta 8 KB uyarısını susturur; dogrula Başlangıç hattı.md için uyarı vermiyor; 485 test OK
- [x] **9** Yayın › Herkese açık sürüm alan notu 14 KB > 8 KB: böl (1. madde büyük; MOT-CEK-3 kararına bağlı) [id:: mot-cek-9] ^mot-cek-9
  - bulundu:: [[Çekirdek#^mot-cek-3|MOT-CEK-3]]
  - kanit:: test 271/271; ölçüm Yayın alan notu 15 KB bölündü 3 parça en büyük 6 KB; dosya: yol-haritasi/alanlar/Yayın
- [x] **10** olay.yaz Windows'ta PermissionError: başka süreç olaylar.jsonl'ı shutil.copy2 ile kopyalarken ekleme düşüyor (yarış denemesinde 300 kopyada 104); kısa yeniden deneme ya da paylaşımlı açılış [id:: mot-cek-10] ^mot-cek-10
  - bulundu:: [[Çekirdek#^mot-cek-7|MOT-CEK-7]]
  - kanit:: test: olay.yaz PermissionError'da 5 sn'ye kadar 10 ms aralıkla yeniden dener; tests/test_canli 2 yeni test (geçici hata toparlanır, kalıcı hata yükselir); 273 test OK, ruff+mypy temiz
- [x] **11** Kalan kararsızlık: canlı _durum'da .tmp çalkalanırken 23 tam koşudan 1'i errors=1 verdi, çıktı kaydedilmediği için test yakalanmadı; koşu çıktısını dosyaya yazan tekrar düzeneği [id:: mot-cek-11] ^mot-cek-11
  - bulundu:: [[Çekirdek#^mot-cek-7|MOT-CEK-7]]
  - kanit:: test 23/23 tekrar koşusu temiz (tests/tekrar_kos.py: koşu çıktısı kos-NN.log, başarısız .BASARISIZ.log + ozet.txt); errors=1 yeniden üretilmedi; ruff+mypy temiz
