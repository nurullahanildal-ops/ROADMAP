---
tur: fikir
id: F-0062
durum: yerlesti
kaynak: kisi
tarih: 2026-12-04
boyut: L
merdiven: 5
dogrulandi: hayir
maddeler: mot-prj-1, mot-prj-1a, mot-prj-1b, mot-prj-2, mot-prj-2a, mot-prj-2b, mot-prj-2c, mot-prj-3, mot-prj-3a, mot-prj-4, mot-prj-4a, mot-prj-4b, mot-prj-5, mot-prj-5a, mot-prj-6, mot-prj-6a
ilerleme: 16/16
uygulandi: 2026-12-05
---
# F-0062 Çoklu proje: sürücü projenin MOTORLAR dalı; madde hedef motorun kendi haritasına açılır

## Amaç

Bir proje oturumundan bağlı motor projelerin yh haritasını yönetmek: fikir, karar ve madde hedef motorun haritasına yazılır, geliştirme hedefin kendi kurallarıyla yürür

Sürücü proje başka depoları motor olarak kullanıyor. Her motorun kendi CLAUDE.md'si ve kuralları var. Sürücü oturumu bunlara
doğrudan yazamıyor. Kişi sürücü oturumunda "Modelleyici motoruna şu özelliği ekle" dediğinde iş sürücünün değil motorun kendi haritasına
açılmalı. yh bütün projelerin ana motoru olur.

## Kabul

- Sürücü oturumunda "Modelleyici motoruna X ekle" denince fikir ve madde motorun haritasına açılır (kaynak izi: sürücü). Sürücünün haritası
  değişmez, yalnız olay satırı yazılır.
- Sürücünün Roadmap'inde ve Harita.html'de salt okunur Motorlar bölümü her motoru ilerlemesiyle gösterir.
- Eklentide proje seçilince o projenin haritası açılır, düğmeler o projeye çalışır.
- `yh --kok <motor> kos` işçisi hedef kökte, hedefin kurallarıyla çalışır ve sürücünün kilidiyle karışmaz.
- Hedefte yh kurulu değilse hiçbir şey yazılmaz, `/yh-kur` önerilir.
- Testler, `ruff` ve `mypy` temiz. Gerçek iki projeli deneme raporu var.

## Boyut gerekçesi

L: motor kaydı ve tarama, hedef çözümü ve yönlendirme, salt okunur Motorlar görünümü, eklenti proje seçici, hedefte koşu ve gerçek
deneme. Altı dal, motor ve eklenti iki ayrı dosya kümesi. Altyapının yarısı hazır (aşağıda), bu yüzden XL değil.

## İç tarama

- `yh sor benzer`: aynı iş yok. İlgili kararlar: K-0279 (her motor kendi deposunda gelişir, bağlantıyı sürücü kendi ayarında tutar),
  K-0280 ("yh başka depoya yazmaz"; K-0283 ile güncellendi: yalnız motor listesindeki projenin harita kasasına yazar).
- Hazır olan, yeniden yazılmaz:
  - `motor/yolharitasi/yerimi.py`: kullanıcı düzeyinde yer imi kaydı (`~/.yolharitasi/yerimleri.jsonl`). `_proje_bul` projeyi ad
    ya da klasör adıyla bulur. `coz` ile `/yh <proje>:<ID>` seçimi çalışır.
  - `motor/yolharitasi/cli.py:35`: genel `--kok` bayrağı. Her komut başka projenin haritasına yöneltilebilir.
  - `motor/yolharitasi/kos.py:2351` (`claude_calistir`): işçi `claude -p` oturumu `cwd=ayar.kod_kok` ile açılır; `--kok` ile hedef
    yüklenirse hedefin kök klasöründe çalışması beklenir (CLAUDE.md cwd'den yüklenir). Başka projeyle hiç denenmedi: 5a'nın testi.
    (Önceki not `kos.py:949` yanlıştı: orası tam test takımı koşusu.)
  - `motor/yolharitasi/kanca.py:271` (`_kok_disi`): kök dışına yazmayı engellemez.
- Eksik:
  - motor listesi ve takma ad yok;
  - metinden hedef proje bulma yok;
  - eklenti yalnız ilk çalışma klasörünü görür (`eklenti/yh-harita/extension.js:745`);
  - TASARIM §14'teki "proje kaydı + `yh portfoy`" planı yapılmamış.
- Gerçek durum: hedef motorlardan biri yalnız CLAUDE.md taşıyor, yh kurulu değil. Kurulum `/yh-kur` ile, kişi onayıyla.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| gastownhall/beads | 29380 | 2026-12-01 | MIT | Go | 1 | ilham | önek → depo yönlendirmesi (`routes.jsonl`); Dolt veritabanı ister, markdown haritayla uyumsuz · liste kaynağı: serbest |
| MrLesk/Backlog.md | 7581 | 2026-12-04 | MIT | TypeScript | 0 | reddet | tek depoya göre; depolar arası iş yok · liste kaynağı: serbest |
| eyaltoledano/claude-task-master | 28602 | 2026-12-02 | NOASSERTION | JavaScript | 0 | reddet | etiketler tek proje içinde · liste kaynağı: serbest |
| ioniks/MarkdownTaskManager | 541 | 2026-06-20 | MPL-2.0 | JavaScript | 1 | ilham | tek HTML sayfası farklı proje klasörlerine bakar: proje seçici için desen · liste kaynağı: serbest |
| nosarthur/gita | 1975 | 2026-10-21 | MIT | Python | 1 | ilham | çok depo listesi ve toplu durum: motor taraması ve portföy satırı için desen · liste kaynağı: serbest |
| alajmo/mani | 799 | 2026-12-03 | MIT | Go | 0 | reddet | çok depoda komut koşturur; harita ve madde kavramı yok · liste kaynağı: serbest |

Platform: Claude Code `--add-dir` başka klasöre yazma izni verir. CLAUDE.md'yi ancak
`CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD` açıksa yükler; `.claude/rules` yüklemesi için hata kaydı var. Yalnız elle çalışma
yardımı olarak kullanılır, asıl yol hedefte koşudur.

## Sorgular

- beads multi-repo routing prefix routes
- Backlog.md multiple projects cross-repo
- claude-task-master multi-project tags cross repository
- Claude Code add-dir additional directories CLAUDE.md loading

## Seçilen yol

Kendimiz: en küçük yeni yapı, var olan yer imi / `--kok` / koşu altyapısının üstüne. Kişi seçimi (K-0284): kayıt ve yönlendirme,
eklenti proje seçici, hedefte geliştirme; ek olarak projeler klasörü taranır ve sürücünün haritasında MOTORLAR dalı olur.

Taşımak yerine bağlamak (K-0282):

- K-0279'a göre her motor kendi deposunda kalır.
- Taşımak her deponun CLAUDE.md'sini, skill'ini, git geçmişini ve testlerini karıştırır; sürücünün korunan yollarına yabancı kod girer.
- MOTORLAR dalı sürücü ayarındaki `[[motor]]` listesidir. Sürücü haritasında kopya madde olmaz (iki kaynak kayar), salt okunur görünüm olur.

Yazma sınırı (K-0283):

- yh yalnız motor listesindeki projenin harita kasasına (fikir, karar, madde) yazar, o projenin kendi ayarı ve motoruyla.
- Kod hedefin kendi koşusunda ya da oturumunda yazılır.

## Neden hazırı değil

- beads yönlendirmeyi yapıyor ama Go ve Dolt veritabanı istiyor; yh'nin markdown haritası ve olay günlüğüyle birleşmez.
- Backlog.md ve task-master tek projeye göre kurulu.
- gita ve mani depolar arasında komut koşturuyor ama madde, karar, fikir kavramı yok.
- Gereken yapının yarısı (yer imi, `--kok`, `/yh <proje>:<ID>`, koşu `cwd`) zaten yh'de. Kalan kısım küçük ve standart kitaplıkla yazılır.

## Lisans

Kod alınmıyor. Depolar yalnız ilham ya da red; indirme yok.

## Yapı taslağı

alan: MOT-PRJ

- 1 Motor kaydı ve tarama | dosyalar: motor/yolharitasi/proje.py, motor/yolharitasi/ayar.py, motor/yolharitasi/cli.py, tests/test_proje.py
  - 1a Motor listesi ayarı ve proje listesi | sade: sürücü ayarına `[[motor]]` (ad, kök göreli ya da mutlak, takma adlar); `yh proje liste` motor başına yh kurulu mu, %, imleç, yarım, açık soru gösterir
  - 1b Projeler klasörünü tarama ve motor ekleme | sade: `yh proje tara [klasör]` her alt klasör için git / CLAUDE.md / yh durumunu listeler; `yh motor ekle <yol> [--takma …]` ayara yazar, hangi klasörün motor olacağını kişi seçer
- 2 Hedefe yönlendirme | sonra: 1a | dosyalar: motor/yolharitasi/proje.py, motor/yolharitasi/fikir.py, motor/yolharitasi/devir.py, skills/yh/, commands/, docs/TASARIM.md, tests/test_proje_yonlendir.py
  - 2a Metinden hedef motoru bulma | sade: `yh proje coz "<metin>"` motor adını Türkçe ek atarak bulur ("Modelleyici motoruna" → Modelleyici); belirsizse seçenek verir; yh kurulu değilse yazmaz, `/yh-kur` önerir
  - 2b Kaynak izi | sade: hedef kartta `geldigi: <sürücü>`; sürücü olay günlüğünde `motor_fikir`; devir kartında "Motorlara açılan" satırı
  - 2c Skill ve komutlar hedefe yönelir | sade: `/yh`, `/yh-fikir`, `/yh-soru` hedef bulunca bütün yh çağrılarını `--kok <hedef>` ile yapar, benzer aramasını hedefte yürütür; TASARIM §14 eki ve yeni §31
- 3 MOTORLAR görünümü | sonra: 1a | dosyalar: motor/yolharitasi/gorunum.py, motor/yolharitasi/haritaveri.py, tests/test_proje_gorunum.py
  - 3a Sürücü haritasında salt okunur Motorlar bölümü | sade: Roadmap ve Harita.html'de motor başına tek satır (%, yarım, sıradaki, soru) ve motor haritasına bağlantı; kopya madde yok
- 4 Eklenti proje seçici | sonra: 1a | dosyalar: eklenti/yh-harita/extension.js, motor/yolharitasi/harita_sayfa.py, tests/test_eklenti_proje.py
  - 4a Panelde proje listesi | sade: panelin başında açık proje, motorları ve yer imleri; seçim panel kökünü değiştirir (`workspaceState`), düğmeler `--kok` ile o projeye çalışır
  - 4b O projede aç ve Koş düğmeleri | sade: "O projede aç" yeni VS Code penceresi açar; "Koş" `yh --kok <motor> kos` çağırır
- 5 Hedefte geliştirme | sonra: 2a | dosyalar: motor/yolharitasi/kos.py, tests/test_kos_hedef.py
  - 5a Sürücü oturumundan motor koşusu | sade: `yh --kok <motor> kos` işçisi hedef kökte, hedefin CLAUDE.md / skill / kilidiyle çalışır; sürücünün koşu kaydı ve kilidiyle karışmaz (test)
- 6 Gerçek deneme | sonra: 2c, 3a, 4a
  - 6a İki projede uçtan uca deneme | sade: bir motora `/yh-kur` (kişi onayı); sürücüde `yh proje tara`, kişi motorları seçer; sürücü oturumunda "Modelleyici motoruna X ekle" denir, madde motorda açılır, sürücü haritasında fark yok; rapor yazılır

## Etki

- Sürücü projeden bağlı bütün motorların işleri tek oturumdan açılır ve izlenir. Her motor kendi kurallarıyla gelişir.
- K-0280 kararı K-0283 ile güncellenir. TASARIM §14'teki "proje kaydı + portföy" planı kısmen kapanır (portföy = 3a).
- F-0061 (sürücü motorun etiketli sürümünü kullansın) ile komşu: motor ayrı depoda kaldığı için o iş kolaylaşır, ayrı kalır.
- Yayın ertelendi (K-0281): bu iş MOT-SRG'den sonra, yayından önce gelir (K-0074).

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Çok proje 2#^mot-prj-2d|MOT-PRJ-2d]], [[Çok proje#^mot-prj-1a|MOT-PRJ-1a]], [[Çok proje#^mot-prj-1b|MOT-PRJ-1b]], [[Çok proje#^mot-prj-1|MOT-PRJ-1]], [[Çok proje#^mot-prj-2a|MOT-PRJ-2a]], [[Çok proje#^mot-prj-2b|MOT-PRJ-2b]], [[Çok proje#^mot-prj-2c|MOT-PRJ-2c]], [[Çok proje#^mot-prj-2|MOT-PRJ-2]], [[Çok proje#^mot-prj-3a|MOT-PRJ-3a]], [[Çok proje#^mot-prj-3|MOT-PRJ-3]], [[Çok proje#^mot-prj-4a|MOT-PRJ-4a]], [[Çok proje#^mot-prj-4b|MOT-PRJ-4b]], [[Çok proje#^mot-prj-4|MOT-PRJ-4]], [[Çok proje#^mot-prj-5a|MOT-PRJ-5a]], [[Çok proje#^mot-prj-5|MOT-PRJ-5]], [[Çok proje#^mot-prj-6a|MOT-PRJ-6a]], [[Çok proje#^mot-prj-6|MOT-PRJ-6]]
<!-- /yh:baglar -->
