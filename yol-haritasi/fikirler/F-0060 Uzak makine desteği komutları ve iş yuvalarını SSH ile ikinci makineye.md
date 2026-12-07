---
tur: fikir
id: F-0060
durum: yerlesti
kaynak: kisi
tarih: 2026-12-04
boyut: XL
merdiven: 2
dogrulandi: evet
maddeler: mot-kos-102, mot-kos-102a, mot-kos-102b, mot-kos-102c, mot-kos-102d, mot-kos-103, mot-kos-103a, mot-kos-103b, mot-kos-103c, mot-kos-104, mot-kos-104a, mot-kos-104b, mot-kos-104c, mot-kos-104d, mot-kos-104e, mot-kos-105, mot-kos-105a, mot-kos-105b, mot-kos-105c, mot-kos-105d, mot-kos-105e
ilerleme: 21/21
uygulandi: 2026-12-04
---
# F-0060 Uzak makine desteği: komutları ve iş yuvalarını SSH ile ikinci makineye dağıt

> Ajan yuvası F-0067 ile değişti, `yh uzak` kaldı (K-0321).

## Amaç

yh koşusu ağır komutları ve sonra tam ajan iş yuvalarını SSH ile erişilen ikinci bir Windows makinesine dağıtır; seçim, harita ve kayıt yalnız ana makinede kalır, çakışma kuralı değişmez, özellik kapalıyken davranış aynıdır.

## Kabul

- Aşama 1: `yh uzak <makine> -- <komut>` bir maddenin testlerini uzak makinede koşar; sonuç özeti ve çıkış kodu doğru gelir; ana makinenin çalışma ağacına ve stash'ine dokunulmaz.
- Aşama 2: paralel koşuda 1 yerel + 1 uzak yuva aynı anda iş yürütür; aynı dosyaya dokunan iki iş hiçbir zaman birlikte başlamaz (`sahiplik.cakisma` değişmez); uzak işin commit'leri ana dala çakışmasız birleşir; `_durum/` yalnız ana makinede değişir.
- Uzak makinede yh komutu koşmaz, harita ve `_durum/` yazılmaz; karar veren tek sürücü ana makinededir.
- `yh makine denetle <ad>` hazır / eksik listesi verir (SSH, git, Python (Mağaza kısayolu sayılmaz), Node, claude kurulu + giriş, yh sürümü, bağımlılıklar); `yh makine kur <ad>` kişiye sorularak kurar, tekrar çalışınca bozmaz.
- Gizli bilgi (`.env`, anahtar, gizlilik taramasına takılan dosya) uzağa otomatik gitmez; eksikse kişiye sorulur.
- SSH yalnız anahtarla; uzak komut yalnız proje kökü ve çıktı klasöründe; yönetici gereken her adım kişiye.
- Windows tuzakları motorda çözülür: uzak PowerShell'e betik `-EncodedCommand` ile gider, CLIXML ilerleme gürültüsü süzülür; belgede ve testte.
- Özellik kapalıyken (`[kos] makineler` yok) tam test takımı bit bit aynı geçer; motor deposunda kişiye özel yol / IP / kullanıcı / makine adı yok, gizlilik testi geçer.

## Boyut gerekçesi

XL: iki aşama (uzak komut, uzak yuva), kullanıcı düzeyi makine ayarı, SSH çekirdeği, kurulum + denetim komutları, sağlık turu genişlemesi, yük koruması, görünüm (şerit, ikinci ajan, kokpit) ve uçtan uca sınama. Taşıma (OpenSSH, git) ve paralel koşunun bütün parçaları hazır.

## İç tarama

- `esdongu.Calistir` (motor/yolharitasi/esdongu.py:33) ve çağrısı (:230): işi çalıştıran adım dışarıdan alınıyor; uzak sürüm aynı imzayla takılır.
- `kos` içindeki `claude -p` başlatıcı (motor/yolharitasi/kos.py:2312): yuva başına oturum kimliği, `yuva.hesap_al` / `hesap_sec` (CLAUDE_CONFIG_DIR); uzak yuvanın hesabı makine ayarından.
- `yuva.oturum_adi` / `yuva_no` (motor/yolharitasi/yuva.py:29, :34), `ONEK = "yuva-"`: `<makine>-yuva-K` adı için genişler.
- `yuva.genislik_neden` (yuva.py:135) + `limit_tavani`: kota notu buraya yazılır.
- `sahiplik.cakisma` (motor/yolharitasi/sahiplik.py:110): değişmez.
- `denetci.saglik_turu` (motor/yolharitasi/denetci.py:176): ölü işçi, süre aşımı, bayat ağaç; uzak yoklama eklenir.
- `is_agaci`, `is_birlestir`: dal açma ve birleştirme aynen kullanılır.
- `[kos] hesaplar` (kos.py:2251): hesap başına limit hazır; makine `hesap` alanı buna bağlanır.
- Kullanıcı düzeyi ayar dosyası yok; `~/.yolharitasi/` klasörü var (yer imleri, gizlilik listesi).
- `yh sor benzer`: benzer açık iş yok; temel biten MOT-KOS-70 (iş ağacı ve yuva).

## Dış tarama

Merdiven 2'de durdu (sistem OpenSSH + git taşımayı yapıyor); dış tarama ilham ve red için yapıldı.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| PowerShell/Win32-OpenSSH | 8403 | 2026-12-03 | yok | - | 3 | kullan | liste kaynağı: serbest; Windows'ta kurulu sistem OpenSSH; `core.sshCommand` bunu gösterir |
| fabric/fabric | 15541 | 2026-04-10 | BSD-2-Clause | Python | 1 | ilham | liste kaynağı: serbest; SSH üstünden komut + bağlam kalıbı; paket kurulumu ister |
| ansible/ansible | 71740 | 2026-12-03 | GPL-3.0 | Python | 1 | reddet | liste kaynağı: serbest; idempotent kurulum fikri alınır; ağır, paket |
| ray-project/ray | 44446 | 2026-12-03 | Apache-2.0 | Python | 0 | reddet | liste kaynağı: serbest; küme çalışma zamanı, bu iş için fazla büyük |

## Sorgular

- K-0261: süre / maliyet sınırı yerelle aynı; uzak makine ayrı Claude hesabı kullanabilir.
- K-0262: commit kimliği ana kimlik + `Yh-Makine: <ad>` izi.
- K-0263: durum geri çekme + sağlık turunda SSH yoklaması.
- K-0264: ayar liste biçiminde, sınama tek makineyle.
- K-0265: ortak bilgi istemde gönderilir.
- K-0266: makine ayarı `~/.yolharitasi/makineler.toml`, proje `[kos] makineler` ile açar.

## Seçilen yol

Kendi ince katmanımız: sistem `ssh` ve `git` alt süreçleri (standart kitaplık). Aşama 1 uzak komut, aşama 2 `esdongu.Calistir`'ın uzak sürümü. Tek karar verici ana makinedeki sürücü.

## Neden hazırı değil

fabric / ansible paket ister ve Windows PowerShell tuzaklarını (BOM, tırnak, CLIXML) yh'nin akışına göre çözmez; ray fazla büyük. yh'nin iş ağacı, yuva, çakışma ve sağlık turu zaten var; eksik yalnız taşıma katmanı.

## Lisans

Yeni bağımlılık yok (standart kitaplık, sistem ssh, git).

## Yapı taslağı

alan: MOT-KOS

- 1 Makine ayarı ve SSH çekirdeği
  - 1a Makine ayarı: kullanıcı düzeyi liste (ad, ssh, kök, çıktı, yuva, yetenek, hesap, yük eşikleri), proje `[kos] makineler` anahtarı; kapalıyken hiç okunmaz, test | sade: İkinci makine bir kez tanımlanır, istenen projede açılır; açılmazsa hiçbir şey değişmez. | dosyalar: motor/yolharitasi/makine.py, tests/test_makine_1a.py
  - 1b SSH çekirdeği: sistem OpenSSH, yalnız anahtar (parola kapalı), PowerShell betiği `-EncodedCommand`, CLIXML süzgeci, komut yalnız kök / çıktı klasöründe, test | sade: Uzak makineye komut güvenli gider; Windows'un tırnak ve gürültü sorunları motorda çözülür. | dosyalar: motor/yolharitasi/uzak_ssh.py, tests/test_uzak_ssh_1b.py
  - 1c `yh makine denetle <ad>`: SSH, git, Python (Mağaza kısayolu sayılmaz), Node, claude kurulu + giriş, yh sürümü, bağımlılıklar; hazır / eksik, salt okur, test | sade: Uzak makinenin işe hazır olup olmadığı tek komutla görülür. | dosyalar: motor/yolharitasi/makine.py, motor/yolharitasi/cli.py, tests/test_makine_1c.py
  - 1d `yh makine kur <ad>`: kişiye sorulur; uzakta proje kopyası (`receive.denyCurrentBranch updateInstead`) + çıktı klasörü, yerelde uzak bağlantı + `core.sshCommand` sistem OpenSSH; tekrar çalışınca bozmaz; yönetici gereken adım kişiye, test | sade: Kurulum tek komut; iki kez çalıştırmak zarar vermez. | dosyalar: motor/yolharitasi/makine.py, motor/yolharitasi/cli.py, tests/test_makine_1d.py
- 2 Aşama 1: uzak komut | sonra: 1
  - 2a `yh uzak <makine> -- <komut>`: dal uzağa gider, ayrı çalışma ağacında koşar, log uzak çıktı klasörüne, özet + çıkış kodu geri; ana ağaç ve stash'e dokunulmaz, test | sade: Ağır komut (test, derleme, render) ikinci makinede koşar, sonuç ana makineye gelir. | dosyalar: motor/yolharitasi/uzak.py, motor/yolharitasi/cli.py, tests/test_uzak_2a.py
  - 2b Gizli bilgi kapısı: `.env`, anahtar ve gizlilik taramasına takılan dosya uzağa otomatik gitmez; eksikse kişiye sorulur, test | sade: Gizli bilgi kendiliğinden başka makineye kopyalanmaz. | dosyalar: motor/yolharitasi/uzak.py, tests/test_uzak_2b.py
  - 2c Madde testi / doğrulaması uzakta: `gerek::` ya da ayardaki komut kalıbıyla, test | sade: Bir maddenin testleri kendiliğinden uzak makinede koşabilir. | dosyalar: motor/yolharitasi/uzak.py, motor/yolharitasi/kos.py, tests/test_uzak_2c.py
- 3 Aşama 2: uzak yuva | sonra: 2
  - 3a `<makine>-yuva-K` oturum adı; `yuva_no` / `oturum_adi` genişler; çakışma kuralı aynı; eski testler bit bit, test | sade: Uzak iş de sıradan bir yuva sayılır; çakışma kuralları aynı kalır. | dosyalar: motor/yolharitasi/yuva.py, tests/test_uzak_yuva_3a.py
  - 3b Uzak işçi: dal uzağa → uzak iş ağacında `claude -p` (oturum = yuva adı, hesap makineden) → uzak commit (ana kimlik + `Yh-Makine` izi) → geri çekme → bugünkü birleştirme ve denetim; uzakta yh komutu ve `_durum/` yok, test | sade: Ajan ikinci makinede çalışır; sonucu ana makine alıp birleştirir. | dosyalar: motor/yolharitasi/uzak_yuva.py, motor/yolharitasi/esdongu.py, tests/test_uzak_yuva_3b.py
  - 3c Makine seçimi: `makine::` / `gerek::` ↔ yetenek; kişi maddesi ve `paralel:: hayir` gitmez; yük koruması kural ucu (süreç adları, GPU sıcaklığı, pil; eşik ayardan), test | sade: Uygun iş uygun makineye gider; makine meşgulken iş gitmez. | dosyalar: motor/yolharitasi/uzak_yuva.py, tests/test_uzak_yuva_3c.py
  - 3d Sağlık turu: SSH erişimi, uzak işin canlılığı ve son adım zamanı, süre aşımı; düşen iş sıraya döner, bağlantı koparsa iş yerelde tek başına yeniden koşar, test | sade: Uzak iş takılırsa ya da bağlantı koparsa iş kaybolmaz. | dosyalar: motor/yolharitasi/denetci.py, tests/test_uzak_yuva_3d.py
  - 3e Sınır ve kota: oturum süresi ve paralel tavanı ortak; ayrı hesapta limit o hesaptan; tavan nedeni ve şerit kota notunu yazar, test | sade: Uzak makine aynı hesapta kotayı artırmaz; ekran bunu açıkça söyler. | dosyalar: motor/yolharitasi/yuva.py, motor/yolharitasi/serit.py, tests/test_uzak_yuva_3e.py
- 4 Görünüm, disk, belge, sınama | sonra: 3
  - 4a `yh ikinci KOD --makine <ad>`, şerit simülasyonu uzak yuvaları gösterir, kokpit "Ajan başlat" makine seçimi, test | sade: Kişi işi hangi makinede başlatacağını seçer ve görür. | dosyalar: motor/yolharitasi/ikinci.py, motor/yolharitasi/serit.py, motor/yolharitasi/harita_sayfa.py, tests/test_uzak_gorunum_4a.py
  - 4b Disk: iş ağaçları ve çıktılar isteğe bağlı uzak çıktı klasörüne, test | sade: Ana makinenin dolan diski rahatlar. | dosyalar: motor/yolharitasi/is_agaci.py, motor/yolharitasi/uzak.py, tests/test_uzak_disk_4b.py
  - 4c Belge: tasarım belgesinde yeni bölüm, koşu başvurusu, README iki dil; Windows SSH tuzakları; ortak bilgi kararı | sade: Uzak makinenin kuruluşu ve kuralları tek yerde yazılı. | dosyalar: docs/TASARIM.md, skills/yh/reference/kos.md, README.md, README.en.md
  - 4d Uçtan uca (sahte ssh, yerel süreç): 1 yerel + 1 uzak yuva aynı anda; aynı dosyalı iki iş birlikte başlamaz; `_durum/` yalnız yerelde; özellik kapalıyken tam takım aynı; gizlilik testi geçer | sade: İki makineli koşu insansız sınanır. | dosyalar: tests/test_uzak_uctan_uca.py
  - 4e Gerçek iki makinede deneme: `makine denetle` + `uzak` ile test + bir uzak yuva işi; kanıt kişi onayı | sade: Özellik gerçek ikinci makinede bir kez denenir. | dosyalar: yol-haritasi/rapor/uzak-makine-deneme.md

## Etki

İşlem gücü (test, derleme, render, GPU), makineye özel işler ve disk ikinci makineye taşınır; her projede elle istem gerekmez. Aynı hesapta Claude kotası artmaz; ayrı hesapla uzak yuva kendi kotasını kullanır. Kişinin ikinci makine projesindeki görev dağıtımı maddesi motor tarafı bitince buna bağlanır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-102|MOT-KOS-102]], [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-103|MOT-KOS-103]], [[Plan yürütücü 18 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-102a|MOT-KOS-102a]], [[Plan yürütücü 18 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-102b|MOT-KOS-102b]], [[Plan yürütücü 18 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-102c|MOT-KOS-102c]], [[Plan yürütücü 18 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-102d|MOT-KOS-102d]], [[Plan yürütücü 18 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-103a|MOT-KOS-103a]], [[Plan yürütücü 18 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-103b|MOT-KOS-103b]], [[Plan yürütücü 18 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-103c|MOT-KOS-103c]], [[Plan yürütücü 18 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-104a|MOT-KOS-104a]], [[Plan yürütücü 18 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-104b|MOT-KOS-104b]], [[Plan yürütücü 18 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-104c|MOT-KOS-104c]], [[Plan yürütücü 18 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-104d|MOT-KOS-104d]], [[Plan yürütücü 18 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-104|MOT-KOS-104]], [[Plan yürütücü 19 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-104e|MOT-KOS-104e]], [[Plan yürütücü 19 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-105a|MOT-KOS-105a]], [[Plan yürütücü 19 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-105b|MOT-KOS-105b]], [[Plan yürütücü 19 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-105c|MOT-KOS-105c]], [[Plan yürütücü 19 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-105d|MOT-KOS-105d]], [[Plan yürütücü 19 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-105e|MOT-KOS-105e]], [[Plan yürütücü 19 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-105|MOT-KOS-105]]
<!-- /yh:baglar -->
