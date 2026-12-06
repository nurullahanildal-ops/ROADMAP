---
tur: fikir
id: F-0073
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
boyut: L
oncelik: hemen
merdiven: 3
dogrulandi: hayir
maddeler: eko-git-1, eko-git-1a, eko-git-2, eko-git-2a, eko-git-2b, eko-git-3, eko-git-3a, eko-git-3b, eko-git-3c, eko-git-4, eko-git-4a, eko-git-4b, eko-git-4c, eko-git-4d, eko-git-5, eko-git-5a, eko-git-5b, eko-git-6, eko-git-6a, eko-git-7, eko-git-7a, eko-git-7b
ilerleme: 22/22
uygulandi: 2026-12-07
---
# F-0073 FAZ 1 Ortak Git altyapısı: Gitea sunucusu, sağlayıcı adaptörü, GitHub aynası

## Amaç

Masaüstünde LAN'a özel Gitea; yh Git işlemleri sağlayıcı adaptöründen geçer; GitHub push aynası; laptop katılım paketi hazır

## Kabul

- Gitea servisi açılışta kendiliğinden başlar; `yh eko saglik git` servis, HTTP 200, SSH `ls-remote` ve sürümü geçti diye raporlar.
- Masaüstü kendi klonundan Gitea'ya push / pull yapar; GitHub aynasındaki `main` Gitea ile aynı SHA'da.
- `refs/yh/*` (sahip, nabız, istek) Gitea'da yarış testiyle çalışır.
- `[git] saglayici` ayarı yoksa yh davranışı bugünkü GitHub davranışıyla bit bit aynı (tam takım geçer).
- Laptop katılım devir kartı şablonu hazır; tam takım + ruff + mypy temiz.

## Boyut gerekçesi

L: yeni sağlayıcı modülü ve 5 dosyadaki `gh` / `origin` çağrılarının taşınması, servis kurulumu, güvenlik duvarı, depo aktarımı ve ayna, ekip seçiminin makine uygunluğu, yedek görevi. Birden çok oturum.

## İç tarama

- `ekip.py` `UZAK = "origin"` sabit; `gh` çağrıları `depo.py`, `ekip_kos.py`, `fikir.py`, `koruma.py`, `ortam.py` içinde. Adaptör bunları tek yere toplar.
- Ekip kipi F-0067 (12/17): `refs/yh/sahip/<id>` atomik sahiplik, `refs/yh/nabiz`, `refs/yh/istek`, `yh ekip al / sina / birlestir`. Yeniden kullanılır.
- MOT-EKP-5a (SSH yuva silme) aynı dosyalara dokunuyor: EKO-GIT-2a onu bekler.
- Uzak makine §30: `~/.yolharitasi/makineler.toml` (laptop 10.77.0.2, SSH çalışıyor), `yh uzak`. Katılım paketi bunun üstüne kurulur.
- `kur_kullanici.py --eksikleri-kur`: katılım denetimi buraya eklenir.
- Masaüstünden GitHub `origin` 404 veriyor (depo laptop sahibinin hesabında, özel): yerel sunucu bunu çözer.

## Dış tarama

Forgejo (codeberg.org/forgejo/forgejo, GitHub'da değil) 2024'te Windows desteğini bıraktı (forgejo.org/faq); masaüstünde WSL ve Docker yok. Gitea REST v1 aynı ailede, ileride geçiş açık kalır. Yıldız ve tarih ağdan doğrulanmadı (`[arastirma] ag = sor`); `yh fikir dogrula F-0073 --ag izinli` ile denetlenir.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| go-gitea/gitea | ? | ? | MIT | Go | 3 | kullan | resmî Windows ikilisi, sc.exe servisi, SQLite, yerleşik SSH; REST v1 Forgejo ile aynı aile |
| charmbracelet/soft-serve | ? | ? | MIT | Go | 1 | ilham | tek ikili, SSH öncelikli; PR ve web arayüzü yok |
| gogs/gogs | ? | ? | MIT | Go | 1 | reddet | Gitea'nın atası; API uyumu ve bakım geride |
| theonedev/onedev | ? | ? | MIT | Java | 1 | reddet | JVM gerekir, iki kişilik LAN için ağır |
| gitbucket/gitbucket | ? | ? | Apache-2.0 | Scala | 1 | reddet | JVM gerekir; Gitea / Forgejo API'siyle uyumsuz |

## Sorgular

- `yh sor benzer "Git sunucusu"`, `"origin"`, `"GitHub"`: aynı iş yok; ekip kipi (F-0067) ve MOT-EKP-5a yeniden kullanılır.
- Kişi kararları: K-0326 (Gitea Windows servisi), K-0329 (GitHub push aynası), K-0327 (`C:\VAREZ-SIRKET\80-SERVIS\gitea\`).

## Seçilen yol

Gitea Windows servisi olduğu gibi kullanılır; yh içinde küçük bir sağlayıcı adaptörü yazılır (`github` = bugünkü gh davranışı, `gitea` = REST v1, urllib). Origin en son ve kişi onayıyla değişir.

## Neden hazırı değil

Gitea hazır kullanılır. yh tarafında `gh` ve `origin` beş dosyaya dağılmış; hazır bir "çok sağlayıcılı Git istemcisi" stdlib kuralına uymaz (paket kurulumu ister). Adaptör ince bir arayüzdür.

## Lisans

Gitea MIT: ikili olarak kullanılır, kaynak değiştirilmez. Lisans dosyası ve SHA256 `araclar/gitea/` altında tutulur. İndirme ve kurulum kişi onayıyla (EKO-GIT-3a).

## Yapı taslağı

alan: EKO-GIT

- 1 Makine kimliği
  - 1a `desktop` kimliği | sade: `yh.makine` ana → desktop; eski nabız ve sahiplik ref'leri taşınır ya da bayat bırakılır; rol `ana` kalır | dosyalar: motor/yolharitasi/ekip.py, tests/test_ekip_sahip.py
- 2 Sağlayıcı adaptörü | sonra: 1
  - 2a Ortak arayüz | sade: uzak_ad, pr_ac, pr_liste, pr_birlestir, depo_gor, ayna_durum; `github` (gh) ve `gitea` (REST v1, urllib; token Kimlik Yöneticisi ya da ortam değişkeni, Git'e yazılmaz); `[git] saglayici` + `uzak`; ayar yoksa github, davranış bit bit aynı | dosyalar: motor/yolharitasi/saglayici.py, tests/test_saglayici.py
  - 2b Çağrıları taşı | sade: depo.py / ekip_kos.py / fikir.py / koruma.py / ortam.py içindeki gh çağrıları ve `UZAK="origin"` adaptöre geçer | sonra: 2a | dosyalar: motor/yolharitasi/depo.py, motor/yolharitasi/ekip.py, motor/yolharitasi/ekip_kos.py, motor/yolharitasi/fikir.py, motor/yolharitasi/koruma.py, motor/yolharitasi/ortam.py, tests/test_saglayici.py
- 3 Gitea kurulumu | sonra: 1
  - 3a Kurulum betiği (kuru önce) | sade: sabit sürüm gitea.exe + SHA256; C:\VAREZ-SIRKET\80-SERVIS\gitea\ (app.ini: SQLite mutlak yol, HTTP 3000, SSH 2222, kayıt kapalı); sc.exe gecikmeli otomatik başlatma; indirme ve kurulum kişi onayı | dosyalar: araclar/gitea/
  - 3b Güvenlik duvarı | sade: 3000/2222 yalnız 10.77.0.2 + yerel; port yönlendirme yok | sonra: 3a | dosyalar: araclar/gitea/
  - 3c Kur ve sağlık | sade: `yh eko saglik git`: servis, HTTP 200, SSH ls-remote, sürüm | sonra: 3b | dosyalar: motor/yolharitasi/eko/saglik.py, motor/yolharitasi/cli.py, tests/test_eko_saglik.py
- 4 Hesap, depo, ayna | sonra: 3
  - 4a Hesap ve SSH anahtarları | sade: kişi hesabı, makine başına anahtar (desktop, laptop), özel depolar | dosyalar: docs/TASARIM.md
  - 4b ROADMAP aktarımı | sade: boş özel depo; `--all --tags` + `refs/yh/*`, force yok; iki tarafta main SHA ve ref sayısı eşit; origin değişmez | sonra: 4a | dosyalar: docs/TASARIM.md
  - 4c GitHub push aynası | sade: kişi sınırlı token'ı Gitea'ya bir kez girer; token Git'e yazılmaz; aynadan sonra GitHub main eşit | sonra: 4b | dosyalar: docs/TASARIM.md
  - 4d Origin geçişi | sade: testler geçince kişi onayıyla origin → Gitea, eski URL `github` adıyla kalır, `[git] saglayici = gitea` | sonra: 4c | dosyalar: .yolharitasi.toml, docs/TASARIM.md
- 5 Ekip kipi genişler | sonra: 2, 4
  - 5a Makine uygunluğu | sade: seçim madde ya da üstündeki `makine::` (desktop / laptop / ikisi) ve `gerek::` (gpu, vram, fiziksel-disk) alanlarına uyar; uymayan iş öbür makineye kalır | dosyalar: motor/yolharitasi/ekip.py, motor/yolharitasi/sahiplik.py, tests/test_ekip_kos.py
  - 5b Sahiplik ve PR Gitea'da | sade: sahip / nabız / istek ref'leri Gitea'da yarış testiyle sınanır; üye PR'ı adaptörle; `yh ekip al` Gitea PR listesini okur | sonra: 5a | dosyalar: motor/yolharitasi/ekip_kos.py, tests/test_ekip_kos.py
- 6 Yedek | sonra: 3
  - 6a Dump görevi | sade: günlük `gitea dump` (Görev Zamanlayıcı) → C:\VAREZ_BACKUPS\gitea\; otomatik silme yok, disk uyarısı; Drive'a yalnız tutarlı zip, canlı .git değil | dosyalar: araclar/gitea/
- 7 Laptop katılım paketi | sonra: 4, 5
  - 7a Katılım denetimi | sade: `kur_kullanici --eksikleri-kur` Gitea erişimi, SSH anahtarı, `yh.makine laptop`, `yh ekip kip uye` adımlarını kapsar; önce salt okunur denetim | dosyalar: kur_kullanici.py, motor/yolharitasi/ortam.py, tests/test_kur_kullanici.py
  - 7b Katılım devir kartı şablonu | sade: başlık "LAPTOP KATILIMI HAZIR — İKİNCİ WINDOWS 11 BİLGİSAYARDA `/yh-kos` BAŞLAT."; içerik: Gitea adresi, makine adı, git kimliği, SSH anahtar adımları, kurulumlar, clone, rol, test komutları, ilk görev kimlikleri | sonra: 7a | dosyalar: README.md, motor/yolharitasi/eko/katilim.py, tests/test_eko_katilim.py

## Etki

FAZ 2 laptop kapısı bu fazın 7b şablonunu bekler. Origin değişimi (4d) en sonda ve kişi onayıyla; o ana dek GitHub davranışı aynı kalır. Masaüstünün push sorunu (404) yerel sunucuyla çözülür. Gizli anahtar Git'e yazılmaz; port yönlendirme yok.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-1a|EKO-GIT-1a]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-1|EKO-GIT-1]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-2a|EKO-GIT-2a]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-2b|EKO-GIT-2b]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-2|EKO-GIT-2]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-3a|EKO-GIT-3a]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-3b|EKO-GIT-3b]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-3c|EKO-GIT-3c]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-3|EKO-GIT-3]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-4a|EKO-GIT-4a]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-4b|EKO-GIT-4b]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-4c|EKO-GIT-4c]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-4d|EKO-GIT-4d]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-4|EKO-GIT-4]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-5a|EKO-GIT-5a]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-5b|EKO-GIT-5b]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-5|EKO-GIT-5]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-6a|EKO-GIT-6a]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-6|EKO-GIT-6]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-7a|EKO-GIT-7a]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-7b|EKO-GIT-7b]], [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-7|EKO-GIT-7]]
<!-- /yh:baglar -->
