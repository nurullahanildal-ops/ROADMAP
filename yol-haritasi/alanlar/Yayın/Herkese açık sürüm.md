---
tur: alan
kategori: "[[Yayın]]"
kod: YAY-HER
---
# Herkese açık sürüm

Amaç: herkese açık sürüm ve ikinci proje (§22.6; Y9).

- [ ] **1** Y9 Herkese açık sürüm (README TR / EN, lisans) + quest3_kask "projeme kur" ile [id:: yay-her-1] [dependsOn:: pil-vz-1, mot-bas-1] ^yay-her-1
  - kisi:: karar
  - kabul:: kurulum planı onaydan önce dosya yazmadı; yh kapsam boş; push kişinin
  - [ ] **1a** Ayrı GitHub reposu: claude-vscode kullanıcı düzeyi genel kurulum (proje bağımsız); önce özel, ikinci projede deneme, sonra açık (K-0007) [id:: yay-her-1a] ^yay-her-1a
    - kabul:: kur_kullanici.py yerine repodan tek komut kurulum; repo açma ve push kişinin
    - kisi:: karar
    - kaynak:: [[F-0001 Başlangıç hattı fikirden soy ağacına, plan bitince]]
  - [ ] **1b** Yayın paketi ayrı repo: yalnız otomasyonlar (motor, skills, commands, hooks, sablonlar, tests, README); yol-haritasi/ kasası, Pilot VAREZ ve VAREZ'e ait her şey dışarıda [id:: yay-her-1b] ^yay-her-1b
    - kabul:: paket listesi tek dosyada; paketi kuran kişiye VAREZ bilgisi gitmez (kişi 2026-11-26)
    - boyut:: M
  - [ ] **1c** VAREZ adaptörünü motordan çıkar: dosya.py VAREZ adaptörü ve saglik.py VAREZ_TASINACAK yerel bağlayıcıya (yayına girmez); motor genel kalır [id:: yay-her-1c] ^yay-her-1c
    - kabul:: motor/ içinde VAREZ sözcüğü 0; VAREZ pilotu bağlayıcıyla eskisi gibi çalışır (test)
    - boyut:: M
    - dosyalar:: motor/yolharitasi/dosya.py, motor/yolharitasi/saglik.py, baglayicilar/
  - [ ] **1d** Gizlilik denetimi: yayın paketinde VAREZ, kişisel yol, e-posta, kullanıcı adı yok; denetim testi yayından önce çalışır [id:: yay-her-1d] ^yay-her-1d
    - kabul:: denetim testi pakette 0 bulgu
    - boyut:: S
  - [ ] **1e** Çok platform başlatıcı: py -3.12 yerine py / python3 seçimi (hooks.json, kur_kullanici.py, SKILL.md); Linux ve macOS'ta çalışır [id:: yay-her-1e] ^yay-her-1e
    - kabul:: Ubuntu'da kanca ve yh komutu çalışır (CI)
    - boyut:: M
    - dosyalar:: hooks/hooks.json, kur_kullanici.py, skills/yh/SKILL.md, skills/yh-kur/SKILL.md
  - [ ] **1f** Lisans: LICENSE dosyası + plugin.json license (öneri MIT) [id:: yay-her-1f] ^yay-her-1f
    - boyut:: S
    - kisi:: karar
  - [ ] **1g** README TR / EN: ne işe yarar, kısa yollar, kurulum; plugin.json repository / homepage / author, marketplace owner (taslak docs/YAYIN-METNI.md) [id:: yay-her-1g] ^yay-her-1g
    - boyut:: M
  - [ ] **1h** CI: GitHub Actions unittest + ruff + mypy, Windows ve Ubuntu [id:: yay-her-1h] ^yay-her-1h
    - boyut:: S
  - [ ] **1i** Kaldırma ve güncelleme: kur_kullanici.py --kaldir; sürüm yükselince biçim göçü yolu [id:: yay-her-1i] ^yay-her-1i
    - kabul:: kur sonra kaldır: kullanıcı klasörü kurulum öncesiyle aynı (test)
    - boyut:: M
  - [ ] **1j** Dil: İngilizce motor çıktısı v1'de var mı yoksa kapsam dışı mı [id:: yay-her-1j] ^yay-her-1j
    - boyut:: S
    - kisi:: karar
  - [ ] **1k** CHANGELOG ve sürüm düzeni (0.1.0 → etiketler) [id:: yay-her-1k] ^yay-her-1k
    - boyut:: S
  - [ ] **1l** Kilometre taşları: v0.1 özel yetenek reposu (ikinci projede deneme), v1.0 açık sürüm; maddeler bağlanır, Bitiş tahmini taşlara göre [id:: yay-her-1l] ^yay-her-1l
    - boyut:: S
    - kisi:: karar
  - [ ] **1m** Tarayıcıyla paylaşım: harita bitince Claude, Claude in Chrome ile GitHub'da yetenek reposunu açar; About, topics, README docs/YAYIN-METNI.md'den; şimdilik bekler (kişi izni 2026-11-26, başlarken son kez söylenir) [id:: yay-her-1m] [dependsOn:: yay-her-1a, yay-her-1b, yay-her-1c, yay-her-1d, yay-her-1e, yay-her-1f, yay-her-1g, yay-her-1h, yay-her-1i, yay-her-1j, yay-her-1k, yay-her-1l] ^yay-her-1m
    - kabul:: repo açık, About + topics yazılı, VAREZ bilgisi yok (gizlilik denetimi 0)
    - boyut:: M
    - kisi:: §8
