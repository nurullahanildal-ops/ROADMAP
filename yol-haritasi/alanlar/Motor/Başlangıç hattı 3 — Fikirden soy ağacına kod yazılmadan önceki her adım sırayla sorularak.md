---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (3. parça)

Amaç: Fikirden soy ağacına: kod yazılmadan önceki her adım sırayla sorularak kurulur; plan bitince kod (F-0001)

- [x] **10** Yarım projede mimari denetim: amaç ↔ mimari, backend, dosya yapısı; düzeltme maddeye, büyük değişiklik kişiye (F-0006) [id:: mot-bas-10] [dependsOn:: mot-bas-2d, mot-srg-1c] ^mot-bas-10
  - kaynak:: [[F-0006 Yarım projede mimari denetim 3 soru]]
  - [x] **10a** Amaç ↔ mimari: geri çıkarılan amaç (2b) + kod haritası (EKL-KUR-1f) ile mimari özet; daha iyi yöntem için benzer projeler (§21.2); gerekçeli öneri [id:: mot-bas-10a] ^mot-bas-10a
    - kaynak:: [[F-0006 Yarım projede mimari denetim 3 soru]]
    - kanit:: test test_mimari 5/5 (yeni: özet dallar / yönler / döngü / merkez / büyük / işaretler, amaç kararı README tahmininden önce, amaç yoksa kart açılmaz, konu: mimari fikir kartı İç tarama özeti + tekrar açmaz + kanıtlı kartın Seçilen yol önerisi özette, CLI yh yarim mimari --fikir); tam takım 221/222, 1 kırmızı ilgisiz (test_devir: son biten MOT-KOS-22b kanıt biçimi); mutasyon 6/6 yakalandı; ruff check + format + mypy temiz; yh dogrula 0 hata; gerçek depoda yh yarim mimari çalıştı (bulunan EKL-KUR-4); dosya: motor/yolharitasi/mimari.py, motor/yolharitasi/cli.py, tests/test_mimari.py, skills/yh/reference/hat.md, docs/TASARIM.md; commit yok
    - bulunan:: 1/1
    - sade:: Amaçla mimariyi karşılaştırır, benzer projelerden gerekçeli öneri çıkarır.
  - [x] **10b** Backend denetimi: katmanlar, veri, API, hata ve test, gizli bilgi; her bulgu sorun ya da madde (bulundu::) [id:: mot-bas-10b] ^mot-bas-10b
    - kaynak:: [[F-0006 Yarım projede mimari denetim 3 soru]]
    - kanit:: test test_backend 7/7 (yeni: altı başlık bulguları Flask örneği: ters katman / atlama, SQL f-dizesi sorun, giriş katmanında SQL, göç yok, OpenAPI yok, doğrulayıcı yok, boş except, .env .gitignore'da değil, kodda AWS + parola sorun, yer tutucu ve .env.example sayılmaz, gizli değer çıktıya yazılmaz; testsiz uç nokta; backend yoksa uygulanmaz; git: izlenen .env sorun, yok sayılan dosya madde değil, git'te sqlite; uygula: sorun düğümü engeller + P0 çözüm, madde bulundu::, dal notuna (yol:) düşer, tekrar yazmaz, harita gizli değer içermez, dogrula 0 hata; JS: express rota, boş catch, şablon SQL, test komutu tanımsız; CLI yh yarim backend --uygula --dugum); tam takım 229/229; mutasyon 8/8 yakalandı; ruff check + format (kendi dosyaları) + mypy temiz; yh dogrula 0 hata; gerçek depoda yh yarim backend çalıştı (backend yok, 1 hata bulgusu); bulunan MOT-BAS-12; dosya: motor/yolharitasi/backend.py, motor/yolharitasi/cli.py, tests/test_backend.py, skills/yh/reference/hat.md, docs/TASARIM.md; commit yok
    - bulunan:: 1/1
    - sade:: Arka uç kodunu katman, veri, hata ve gizli bilgi açısından denetler.
  - [x] **10c** Dosya yapısı: şablon çekirdeğiyle (MOT-BAS-1h) karşılaştır; gerekirse çekirdek önerisi (klasör iskeleti taslağı) [id:: mot-bas-10c] ^mot-bas-10c
    - kaynak:: [[F-0006 Yarım projede mimari denetim 3 soru]]
    - kanit:: test test_yapi 9/9 (yeni: çekirdek var / eşdeğer / yok (lib, spec, kod taşıyan motor/ src eşdeğeri, test/ projeye özgü sayılmaz), kökte dağınık kod büyük + kisi:: karar (setup.py / test hariç, hedef eşdeğer klasör), kökte test, betik, test/ + tests/ ikiz, büyük projede docs yok, küçük projede docs / scripts gerekmez, kalabalık kök, README, git'te .gitignore yok, git'te __pycache__, CLAUDE.md yok / eksik (yh bloğu, komutlar, klasörler), projenin `[[duzen]]` listesi şablonun yerine, çekirdek önerisi iskelet taslağı (var / eşdeğer ad korunur / aç / gerek yok), uygula bulundu:: + ice:: denetim:yapi + dal notuna / kök dalına / düğüme alan, büyük madde sira.kapi kişi kapısı, tekrar yazmaz, dogrula 0 hata, CLI yh yarim yapi --uygula); tam takım 248/249, 1 kırmızı ilgisiz (test_devir.test_kendi_haritasi: gerçek haritada son biten MOT-KOS-23f kanıt biçimi); mutasyon 7/7 yakalandı; ruff check temiz, ruff format (kendi dosyaları) temiz, mypy temiz; yh dogrula 0 hata; gerçek depoda yh yarim yapi çalıştı (README yok: YAY-HER-1g'de planlı; CLAUDE.md'de yh bloğu yok); dosya: motor/yolharitasi/yapi.py, motor/yolharitasi/cli.py, tests/test_yapi.py, skills/yh/reference/hat.md, docs/TASARIM.md; commit yok
    - sade:: Dosya düzenini standart çekirdekle karşılaştırır, gerekirse yeni düzen önerir.
  - [x] **10d** Bulgular haritaya: küçük düzeltme doğrudan madde; büyük mimari değişiklik kisi:: karar kapısı + tek turda soru (ölçüt: dokunduğu alan / çekirdek klasör) [id:: mot-bas-10d] ^mot-bas-10d
    - kaynak:: [[F-0006 Yarım projede mimari denetim 3 soru]]
    - kanit:: test test_bulgular 9/9 (yeni: ölçüt alan sayısı / kod çekirdeği klasörü / bayrak, test klasörü çekirdek değil; mimari kart önerisi kanıtlı + cevap kısmen/değil büyük; uygula küçük madde kapısız, büyük kisi:: karar + sira.kapi kişi, tek karar maddesi [?] bütün büyük kodları soruda, yeniden çalışınca eklemez ve ikinci soru açmaz; onay hepsi: onay:: + kapı açılır + karar maddesi biter; kodla seçim: seçilmeyen iptal; anlaşılmayan cevap hata; liste sonradan değişti: onay reddedilir, --sor aynı karar maddesini yeni imzayla sorar, eski seçenek / cevap silinir; hiçbiri: hepsi iptal; backend ters katman iki dal alanı büyük, SQL sorunu kapıya girmez; yapi --uygula da ortak ölçüt; CLI yh yarim bulgular göster / --uygula --oneri); tam takım 258/258; mutasyon 13/13 yakalandı; ruff check + format (kendi dosyaları) + mypy temiz; yh dogrula 0 hata; gerçek depoda yh yarim bulgular çalıştı (2 küçük, 0 büyük); dosya: motor/yolharitasi/bulgular.py, motor/yolharitasi/yapi.py, motor/yolharitasi/backend.py, motor/yolharitasi/mimari.py, motor/yolharitasi/cli.py, tests/test_bulgular.py, skills/yh/reference/hat.md, docs/TASARIM.md; commit yok
    - sade:: Denetim bulgularını haritaya işler, büyük değişiklikleri kişiye sorar.
  - [x] **10e** Uçtan uca: örnek yarım projede 3 soru maddelere döner; boşluk analizi (2e) denetimden sonra (test_uctan_uca) [id:: mot-bas-10e] ^mot-bas-10e
    - kaynak:: [[F-0006 Yarım projede mimari denetim 3 soru]]
    - kanit:: test 260/260 OK (test_uctan_uca 2/2; test_yarim_projede_uc_soru_maddelere_doner: ağaç→mimari/backend/yapı bulguları bulundu:: maddeye, büyükler kisi::karar tek soru, onay sonrası sıradaki boşluk analizi 2e) · ruff temiz · mypy 39 dosya temiz · dosya: tests/test_uctan_uca.py
    - sade:: Yarım örnek projede denetim sorularının işlere dönüştüğünü baştan sona dener.
- [x] **11** Birden çok açık hat: aşama komutları (dallar / maddeler / kapanis) ilk açık hattı seçer; iki kısa hat aynı anda açıkken hat seçimi (--hat <ID>) [id:: mot-bas-11] ^mot-bas-11
  - bulundu:: [[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-1p|MOT-BAS-1p]]
  - kanit:: test 374/374 OK (test_hat.CokluHatTesti 2/2: iki kısa hat açıkken seçimsiz ilk açık hat, hat.secili_hat / --hat <ID> hat üstü ya da aşama ID'siyle öteki hat, dallar ekle seçilen hatta, durum çoklu açık hat ipucu) · ruff temiz · mypy 48 dosya temiz · dosya: motor/yolharitasi/hat.py
  - bulunan:: 1/1
  - sade:: Aynı anda birden çok açık hat varsa hangisiyle çalışılacağı seçilebilir.
- [x] **12** yh kapsam: ice:: yarim:… / denetim:… anahtarlı maddeler `[[ice]]` kaynağı olmadığı için 'kaynakta yok (kapandı)' sayılıyor; kaynagi_kapanan yalnız `[[ice]]` birim anahtarlarına baksın [id:: mot-bas-12] ^mot-bas-12
  - bulundu:: [[Başlangıç hattı 3 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-10b|MOT-BAS-10b]]
  - kanit:: ice.kaynagi_kapanan yalnız `[[ice]]` önekli anahtarlara bakar (ICE_ONEK); yarim:/denetim:/ayikla:/bosluk: sayılmaz; test_ice.test_baska_ureticinin_anahtari_sayilmaz; 375 test OK, ruff + mypy temiz
  - sade:: Kapsam kontrolü kaynağı olmayan kayıtları yanlışlıkla kapanmış saymasın.
