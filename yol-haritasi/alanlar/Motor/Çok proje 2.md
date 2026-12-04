---
tur: alan
kategori: "[[Motor]]"
kod: MOT-PRJ
---
# Çok proje (2. parça)

- [x] **2d** Hedef motor CLI bağlantısı: yh proje coz ve yh fikir --motor [id:: mot-prj-2d] [dependsOn:: mot-prj-2c] ^mot-prj-2d
  - ust:: mot-prj-2
  - kabul:: yh proje coz <metin> coz_satir basar (--json); yh fikir <başlık> --motor <ad> motor_fikir_ac çağırır, kurulu değilse yazmaz /yh-kur önerir; testler
  - efor:: sonnet-medium
  - oncelik:: P2
  - dosyalar:: motor/yolharitasi/cli.py,tests/test_proje_yonlendir.py
  - kaynak:: [[F-0062 Çoklu proje sürücü projenin MOTORLAR dalı]]
  - sade:: Başka projeye fikir açma ve hedef bulma komut satırından çalışsın
  - bulundu:: mot-prj-2c
  - kanit:: cli.py: yh proje coz <metin> coz_satir/--json (bulundu değilse çıkış 1); yh fikir <başlık> --motor <ad> proje.coz ile çözüp motor_fikir_ac çağırır, kurulu değilse yazmaz coz_satir /yh-kur önerir. tests/test_proje_yonlendir.py CliTesti 3 test; mot-prj-2d listesi 1038 test OK (skip 5); ruff + mypy temiz
- [ ] **8** Harita sayfasında Motorlar bölümünü çiz [id:: mot-prj-8] ^mot-prj-8
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/harita_sayfa.py,eklenti/yh-harita/extension.js,tests/test_eklenti_proje.py
  - sade:: Panel ve harita sayfası bağlı motorları ilerlemesiyle salt okunur gösterir
  - bulundu:: mot-prj-3a
  - oncelik:: P1
- [ ] **9** Yeni projede varsayılan harita klasörü öteki proje adı sayılıyor [id:: mot-prj-9] ^mot-prj-9
  - efor:: sonnet-medium
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/gizlilik.py,tests/test_gizlilik.py
  - sade:: Başka projede yh dosyaları yanlışlıkla kişisel bilgi sayılıp commit dışında kalmasın
  - bulundu:: mot-prj-6a
- [ ] **10** Hedef motor bulmada ünsüz yumuşaması [id:: mot-prj-10] ^mot-prj-10
  - efor:: sonnet-medium
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/proje.py,tests/test_proje_yonlendir.py
  - sade:: Kayıp projesine 'kayıba yaz' denince de hedef bulunsun
  - bulundu:: mot-prj-6a
- [x] **11** Oto commit hatasında git uyarıları gerçek nedeni gizliyor [id:: mot-prj-11] ^mot-prj-11
  - efor:: sonnet-medium
  - oncelik:: P2
  - dosyalar:: motor/yolharitasi/koruma.py,tests/test_koruma.py
  - sade:: Commit atılamayınca kayıtta asıl neden görünsün, satır sonu uyarıları değil
  - bulundu:: mot-prj-6a
  - kanit:: py -3.12 -m unittest (paketteki 6 dosya): 56 test OK; tests.test_kanit_commit_19 + tests.test_kos_sonu_ozeti: 25 test OK; uvx ruff check . temiz; uvx mypy motor temiz. dosya: motor/yolharitasi/koruma.py, tests/test_koruma.py
- [x] **12** İstek I-0015: sorun S-0075 için çözüm üret [id:: mot-prj-12] ^mot-prj-12
  - oncelik:: P0
  - kaynak:: istek I-0015
  - sade:: Panelden gelen sorun isteği çözülür.
  - efor:: sonnet-medium
  - bulundu:: mot-prj-2c
  - kanit:: test 67/67 tests/test_proje.py tests/test_proje_yonlendir.py tests/test_proje_gorunum.py tests/test_eklenti_proje.py tests/test_skill_tur_bag_119.py tests/test_istek.py · dosya: .claude/skills/mot-prj/SKILL.md · yeni kod yok: S-0075 MOT-PRJ-7 ile kapandı (commit 7b0704e0), bu madde istek I-0015'ten doğan kopya; 88 satır, CR 0; kopya açılma hatası ayrı iş
  - bulunan:: 0/1
