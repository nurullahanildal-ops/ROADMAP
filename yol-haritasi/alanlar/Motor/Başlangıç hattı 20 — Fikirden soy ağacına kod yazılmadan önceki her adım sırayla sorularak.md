---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (20. parça)

- [ ] **155** Önlem: Skill önerisi maddesi .claude yazımında kişiye bağlı [id:: mot-bas-155] ^mot-bas-155
  - oncelik:: P2
  - ders:: Skill önerisi maddesi .claude yazımında kişiye bağlı
  - kaynak:: ders Skill önerisi maddesi .claude yazımında kişiye bağlı
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
- [x] **156** Yarım projeye kurulumda deneme kalıntısı, bayat CANLI.md ve öteki proje adı sızıntısı önlenir [id:: mot-bas-156] ^mot-bas-156
  - kabul:: 1) Geçici klasördeki deneme projesi gerçek ~/.yolharitasi/yerimleri.jsonl'e yer imi yazmaz; yer imi yazımı eski geçici kalıntıyı ayıklar (YH_EV verilmişse dokunmaz). 2) yh saglik: geçici yer imi kalıntısı, bayat CANLI.md ('Şimdi yürüyen' ama koşu yok ya da bayat) ve kasa notlarında öteki proje adı uyarısı (ad yazılmaz, dosya yazılır); yh-kur kurulum sonunda saglik koştuğu için kurulumda yakalanır. 3) karar_yaz soru / cevap / seçenek / gerekçedeki öteki proje adını maskeler. 4) Önce kırmızı test, sonra düzeltme; tam takım.
  - efor:: sonnet-medium
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/yerimi.py, motor/yolharitasi/saglik.py, motor/yolharitasi/gizlilik.py, motor/yolharitasi/bilgi.py, tests/test_kurulum_onlem_yarim.py
  - sade:: Kurulan projede deneme izleri, eski koşu notu ve başka proje adları sorun çıkarmaz.
  - bulundu:: mot-bas-153
  - kanit:: test 8/8 (tests.test_kurulum_onlem_yarim) · ruff ve mypy temiz · ilgili testlerde kalan bekçi kırığı tabanda da var (değişmeyen eski karar notu)
  - bulunan:: 0/1
- [-] **157** Önlem: Uzak ajan istemi ssh stdin'inden 4 KB üstünde takılır [id:: mot-bas-157] ^mot-bas-157
  - oncelik:: P3
  - ders:: Uzak ajan istemi ssh stdin'inden 4 KB üstünde takılır
  - kaynak:: ders Uzak ajan istemi ssh stdin'inden 4 KB üstünde takılır
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - soru:: MOT-BAS-157: sahibi kapanmış, başka işleri kilitliyor; sahipliği zorla alalım mı?
  - sorun:: S-0077
  - secenek:: Şimdi yap
  - secenek:: Bekle, sonra sor
  - secenek:: Hayır, iptal
  - oneri:: Şimdi yap
  - karar:: K-0294
  - iptal:: K-0299: ssh uzak yuva yolu ölü kod, yerini F-0067 GitHub ekip kipi (MOT-EKP) aldı
- [ ] **158** Önlem: Koşu durunca CANLI.md eski kalıyor [id:: mot-bas-158] ^mot-bas-158
  - oncelik:: P1
  - ders:: Koşu durunca CANLI.md eski kalıyor
  - kaynak:: ders Koşu durunca CANLI.md eski kalıyor
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
- [ ] **159** Önlem: Testler TEMP'i yh-örnek klasörleriyle doldurdu [id:: mot-bas-159] ^mot-bas-159
  - oncelik:: P1
  - ders:: Testler TEMP'i yh-örnek klasörleriyle doldurdu
  - kaynak:: ders Testler TEMP'i yh-örnek klasörleriyle doldurdu
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
- [/] **160** Önlem: Uzak ajan istemi ssh stdin'inden büyükte takılır; scp ile dosya gönder [id:: mot-bas-160] ^mot-bas-160
  - oncelik:: P1
  - ders:: Uzak ajan istemi ssh stdin'inden büyükte takılır; scp ile do
  - kaynak:: ders Uzak ajan istemi ssh stdin'inden büyükte takılır; scp ile do
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - soru:: MOT-BAS-160 uzak SSH yoluna scp ile dosya gönderme istiyor; K-0299 ise tüm SSH yolunu siliyor (MOT-BAS-157/158 iptal). 160 da iptal edilsin mi?
  - secenek:: 160'ı da iptal et (K-0299 kapsamı)
  - secenek:: SSH yolu silinene kadar scp gönderimini yine de yaz
  - oneri:: 160'ı da iptal et (K-0299 kapsamı)
  - karar:: K-0301
