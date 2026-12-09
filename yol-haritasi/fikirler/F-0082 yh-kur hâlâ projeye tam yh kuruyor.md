---
tur: fikir
id: F-0082
durum: yerlesti
kaynak: kisi
tarih: 2026-12-07
boyut: XL
merdiven: 1
dogrulandi: evet
maddeler: eko-ckr-6, eko-ckr-6a, eko-ckr-6b, eko-ckr-6c, eko-ckr-6d, eko-ckr-7, eko-ckr-7a, eko-ckr-7b, eko-ckr-7c
ilerleme: 9/9
uygulandi: 2026-12-10
---
# F-0082 yh-kur hâlâ projeye tam yh kuruyor (yh init: harita, hafıza, kilometre projede);

## Amaç

yh-kur ekosistem akışı: proje kaydı (yh proje ekle, motor) + projede yalnız hafif .yolharitasi.toml kimliği

Kurulum (yeni makine ya da yeni proje) TASARIM §32'nin ürettiği düzeni kurar: yh her projeye kurulmaz, proje yh'ye kaydolur;
makine katılımı §32 klasör düzenine (K-0342); kullanıcı düzeyine yalnız çekirdek (K-0343). Kaynak: /yh-soru 2026-12-07, kişinin
ekosistem istemi ("Yol haritası her projeye kurulmaz, her proje yol haritasına kurularak … yönetilir").

## Kabul

- "projeme kur" dendiğinde projeye yalnız hafif `.yolharitasi.toml` (kimlik + bağlantı) yazılır; harita, hafıza, kilometre
  ROADMAP deposunda o projenin motor kaydı altında durur (`yh proje ekle`, `[[motor]]`).
- Yeni makine katılımı depoyu `C:\VAREZ-SIRKET\00-YOL-HARITASI\ROADMAP\`'e kurar; var olan klon taşınmaz (FAZ 6'ya kalır).
- `kur_kullanici.py` kullanıcı düzeyine yalnız çekirdeği (/yh, yh-kur, kancalar) kurar; iş türü skill'leri ROADMAP deposunda kalır.
- Eski düzenle kurulmuş projeler bozulmaz (geçiş yolu ya da uyarı).

## Boyut gerekçesi

XL: motorda kod kökü ile harita kökü ayrımı 24 modüle dokunur (`relative_to(ayar.kok)`), commit iki depoya bölünür (git, koşu,
ekip, kancalar); üstüne yeni `yh proje kaydol` akışı, yh-kur skill'i ve eski düzen uyarısı gelir. Kişi kararı K-0361.

## İç tarama

Sorgu bulgusu S-6314fd (geçiş ?, önem YÜKSEK, karar K-0341):

- özet: yh-kur hâlâ projeye tam yh kuruyor (yh init: harita, hafıza, kilometre projede); ekosistem ilkesi 'proje yh'ye kaydolur' ile çelişiyor
- kanıt: skills/yh-kur/SKILL.md:42
- mercek: teshis

Aynı kök nedenin öteki bulguları (bu kartın kapsamı):

- S-3859b2 (YÜKSEK): §32 "yh her projeye kurulmaz" ilkesi var ama FAZ 0–9'da yh-kur / kur_kullanici'yı ona çeviren madde yok.
  Kanıt: docs/TASARIM.md:1646.
- S-1a71fe (ORTA): laptop katılımı (EKO-KTL-2a) klon yerini söylemiyor. Kanıt: F-0074 satır 75. Karar K-0342.
- S-dc2215 (ORTA): kur_kullanici bütün yh skill / komut / kancalarını kullanıcı düzeyine kuruyor; FAZ 4 yalnız envanter
  (EKO-BYN-2a). Kanıt: kur_kullanici.py:99. Karar K-0343.
- Kök neden: ekosistem planı (F-0072–F-0081) kurulumu yalnız "makine katılımı" (Git, SSH, rol) olarak ele aldı; "proje kurulumu"
  (yh-kur) ve "kullanıcı düzeyi kurulum kapsamı" hiçbir faza bağlanmadı.
- Yeniden kullanılacak: `yh proje ekle` / `[[motor]]` (F-0062), `yh kur --kesif` (salt okuma keşif), F-0073 7a / F-0074 2a
  katılım paketi, EKO-BYN-2c ajan → beceri eşlemesi.

Merdiven 1 (/yh-fikir, 2026-12-07): projede kısmen var.

- `yh sor benzer` → benzer kayıt yok. İlgili maddeler: EKO-CKR-1b Proje kaydı, EKO-KTL-2a Kurulum ve klon, EKO-DSK-1..4 taşıma.
- `Ayar.harita = kok / proje.harita` (motor/yolharitasi/ayar.py:313-325) mutlak yolu zaten alır; ama 24 modül haritayı proje
  kökünün altında sayar (`relative_to(ayar.kok)`: kos, kanca, ekip_kos, kurulum, saglik, cli …) ve commit tek depoya gider.
- `yh proje ekle` / `[[motor]]` (proje.py:288) yalnız sürücü ayarına yazar; motorun haritası projede varsayılır.
- `kurulum.init(harita=…)` (kurulum.py:80) harita yolunu parametre alır: iskelet yeniden kullanılır.
- S-dc2215 düzeltmesi: `kur_kullanici.beklenen()` (kur_kullanici.py:94) zaten yalnız çekirdeği kurar (skills yh, yh-kur;
  commands yh*.md; kancalar; yh-denetci). İş türü skill'leri depoda `.claude/skills/`. Kullanıcı düzeyindeki öteki skill'ler
  kur_kullanici'dan gelmez; FAZ 4 EKO-BYN-2 envanteri kapsar. Burada yalnız koruyucu test (K-0343).

## Dış tarama

Merdiven 1. basamakta durdu: iş yh'nin kendi ayar ve kurulum modeli; var olan kod (Ayar, kurulum.init, proje.ekle) temel.
Dış depo gerekmiyor.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

Ağ sorgusu yapılmadı (merdiven 1, iç tarama yeterli).

## Seçilen yol

Kendimiz (K-0360, kişi dört önerinin hepsini seçti): (1) harita ROADMAP deposunda `projeler/<ad>/` (K-0362), motor kod kökü ile
harita kökünü ayırır; (2) `yh proje kaydol` + yh-kur skill'i: projeye yalnız hafif `.yolharitasi.toml`; (3) yeni makine klonu
§32 yoluna: EKO-KTL-2a kabulüne ek (K-0342); (4) eski düzenli projelerin haritası FAZ 6'da manifestli taşınır (ayrı kart, EKO-DSK).

## Neden hazırı değil

Harita / kod ayrımı yh'nin kendi ayar, commit ve koşu modeline bağlı; dışarıda karşılığı yok. Monorepo araçları (git subtree,
submodule) haritayı projeye geri bağlar ve §32 "proje kendi git'ini korur" ilkesini bozar.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-CKR

- 1 Harita ROADMAP'te: kod kökü ile harita kökü ayrılır
  - 1a Ayar ayrımı | sade: `[proje] harita` ROADMAP'e göreli `projeler/<ad>`; `Ayar` kod kökü ile harita deposu kökünü ayrı tutar; eski düzen bit bit aynı | dosyalar: motor/yolharitasi/ayar.py, motor/yolharitasi/kurulum.py, tests/test_ayar.py
  - 1b Kök varsayımı kalkar | sade: haritayı proje kökünün altında sayan 24 modül harita köküne göre yol üretir; eski düzende çıktı değişmez | sonra: 1a | dosyalar: motor/yolharitasi/
  - 1c İki depoya commit | sade: harita değişikliği ROADMAP deposuna, kod proje deposuna (yh commit, koşu, ekip, kancalar); force push yok | sonra: 1b | dosyalar: motor/yolharitasi/git.py, motor/yolharitasi/kos.py, motor/yolharitasi/ekip_kos.py, motor/yolharitasi/kanca.py
  - 1d Uçtan uca | sade: geçici proje + geçici ROADMAP kopyasında koşu bir maddeyi bitirir, iki depoda doğru commit; tam takım yeşil | sonra: 1c | dosyalar: tests/test_uzak_harita.py
- 2 yh-kur kaydol akışı | sonra: 1
  - 2a `yh proje kaydol <yol>` | sade: `[[motor]]` kaydı + projede yalnız hafif `.yolharitasi.toml` + ROADMAP'te `projeler/<ad>/` iskeleti (proje.ekle + kurulum.init yeniden kullanılır) | dosyalar: motor/yolharitasi/proje.py, motor/yolharitasi/cli.py, tests/test_proje.py
  - 2b yh-kur skill'i kaydola döner | sade: SKILL adım 3 `yh init` yerine `yh proje kaydol`; koruyucu test: kur_kullanici iş türü skill'i kurmaz (K-0343) | sonra: 2a | dosyalar: skills/yh-kur/SKILL.md, tests/test_eklenti.py, tests/test_kur.py
  - 2c Eski düzen uyarısı | sade: projede tam harita varsa kaydol durur ve geçişi (FAZ 6 kartı) söyler; eski proje bozulmaz | sonra: 2a | dosyalar: motor/yolharitasi/proje.py, tests/test_proje.py

## Etki

FAZ 6 geçiş kartı ve FAZ 7 kokpit (Projeler sekmesi) bu ayrımı kullanır. Eski düzenli projeler (Doublepc, BukalemunColors …)
geçişe kadar bugünkü gibi çalışır. Dağılım: 1 masaüstü (motor), 2 laptop (skill, kayıt) yapılabilir.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-6d|EKO-CKR-6d]], [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-7a|EKO-CKR-7a]], [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-7b|EKO-CKR-7b]], [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-7c|EKO-CKR-7c]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-6a|EKO-CKR-6a]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-6b|EKO-CKR-6b]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-6c|EKO-CKR-6c]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-6|EKO-CKR-6]], [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-7|EKO-CKR-7]]
<!-- /yh:baglar -->
