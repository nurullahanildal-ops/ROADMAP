---
tur: fikir
id: F-0058
durum: yerlesti
kaynak: kisi
tarih: 2026-12-04
boyut: L
merdiven: 5
dogrulandi: evet
maddeler: mot-bas-133, mot-bas-133a, mot-bas-133b, mot-bas-134, mot-bas-134a, mot-bas-134b, mot-bas-135, mot-bas-135a, mot-bas-135b, mot-bas-136, mot-bas-136a, mot-bas-136b
ilerleme: 12/12
uygulandi: 2026-12-04
---
# F-0058 Başsız fikir sürücüsü: dış ajan fikir hattını adım adım sürer

## Amaç

Sesli asistan gibi bir dış ajan yh fikir hattını JSON adımlarla sürer: not, soru turu kutuya, araştırma, kart, yerleştirme ve koşu; kişi yalnız telefondan cevap verir.

## Kabul

- `yh fikir baslat "<not>" --json [--ajan AD]` bir sürücü kaydı açar ve ilk adımı döner: `{"kimlik", "adim", "bekliyor", "sorular", "sonraki_komut"}`.
- `yh fikir surdur <kimlik> --json` kaldığı adımdan sürer; bekleyen soru varsa `bekliyor: kutu` döner, cevap gelince bir sonraki adıma geçer.
- Soru turu süzgeçten geçer: SOR olanlar kutuya (F-0056), CEVAP / OTONOM olanlar karar olur.
- Araştırma adımı başsız (claude CLI) yürür, `[arastirma] ag` kuralına uyar; süre ve jeton ölçülür.
- Kart doldurulur, `dogrula` ve `yerlestir` zincirlenir; yerleşen maddeler koşuya verilir.
- Uçtan uca test: sahte kanal + sahte claude komutuyla "site yap" notu insan eli değmeden kutuya soru düşürür, cevap gelince kart yerleşir, koşu ilk maddeyi alır.

## Boyut gerekçesi

L: yeni bir adım makinesi modülü, fikir hattının her adımına başsız giriş, araştırma için başsız model çağrısı, koşuya devir ve uçtan uca test. Fikir hattı, süzgeç ve koşu hazır, ama bugün yalnız Claude Code sohbetinden (plan kipi, soru penceresi) sürülüyor.

## İç tarama

- `fikir.py` (yh fikir: kart, arastir, dogrula, yerlestir): sürücü bu eylemleri sırayla çağırır.
- `skills/yh/reference/fikir.md`: merdiven ve soru turları; sürücü aynı sırayı izler.
- `kos.py` + `commands/yh-kos.md`: başsız işçi zinciri (`yh kos sonraki`, `kos kaydet`); yerleşen maddeler buraya devredilir.
- `suzgec.suz` (motor/yolharitasi/suzgec.py:178): soru turu süzgeci.
- `hat.py` başlangıç hattı: yeni projede aşama soruları; sürücü yeni proje notunda hattı başlatır.
- Kararlar: K-0255, K-0256, K-0258.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| anthropics/claude-code | 158011 | 2026-12-03 | yok | TypeScript | 3 | kullan | liste kaynağı: serbest; `claude -p` başsız çağrı; kurulu, kos işçisi zaten kullanıyor |
| langchain-ai/langgraph | 45783 | 2026-12-03 | MIT | Python | 2 | ilham | liste kaynağı: serbest; kesme / sürdürme ile insan döngüde durumlu adım makinesi; paket kurulumu ister |
| humanlayer/humanlayer | 12996 | 2026-12-03 | Apache-2.0 | TypeScript | 1 | ilham | liste kaynağı: serbest; ajan uzun işte insanı kanaldan çağırır |
| OpenHands/OpenHands | 94830 | 2026-12-03 | MIT | TypeScript | 1 | ilham | liste kaynağı: serbest; başsız ajan koşusu, olay akışı |
| danielmiessler/LifeOS | 20726 | 2026-11-18 | MIT | TypeScript | 2 | ilham | liste kaynağı: serbest; mevcut durum → ideal durum döngüsü, tek cümle / özet / tam metin merdiveni, kişi yönü onaylar |
| danielmiessler/Fabric | 44843 | 2026-12-01 | MIT | Go | 0 | reddet | liste kaynağı: serbest; istem kitaplığı, adım makinesi değil |

## Sorgular

- K-0255: dış ajan yh'yi sürer.
- K-0256: yh'de yalnız dış ajan işleri.

## Seçilen yol

Kendi adım makinemiz (standart kitaplık, durum JSON dosyası); araştırma ve kart doldurma başsız claude çağrısı; soru kutusu F-0056; dış eylem kapısı F-0057.

## Neden hazırı değil

langgraph ve benzerleri paket kurulumu ister ve kendi çalışma zamanını getirir; yh'nin fikir hattı, süzgeci ve koşusu zaten var, eksik yalnız bunları sohbet olmadan sıraya koyan ince sürücü.

## Lisans

Yeni bağımlılık yok (standart kitaplık). claude CLI kurulu araç olarak çağrılır.

## Yapı taslağı

alan: MOT-BAS

- 1 Adım makinesi
  - 1a `yh fikir baslat "<not>" --json`: sürücü kaydı, adım listesi (benzer, soru, araştır, kart, doğrula, yerleştir, koş), ilk adımın JSON çıktısı, test | sade: Bir ajan tek komutla yeni fikir başlatır, ne yapılacağını JSON olarak alır. | dosyalar: motor/yolharitasi/surucu.py, motor/yolharitasi/cli.py, tests/test_surucu_1a.py
  - 1b `yh fikir surdur <kimlik> --json`: kaldığı adımdan, bekleyen soruda `bekliyor: kutu`, test | sade: Ajan her an kaldığı yerden sürdürür; cevap bekliyorsa bunu bilir. | dosyalar: motor/yolharitasi/surucu.py, tests/test_surucu_1b.py
- 2 Soru turu ve araştırma | sonra: 1
  - 2a Soru turu: eksik amaç / kabul / boyut / alan soruları süzgeçten, SOR kutuya, CEVAP / OTONOM karara, test | sade: Kişiye yalnız gerçekten gereken sorular gider, gerisini yh kendisi cevaplar. | dosyalar: motor/yolharitasi/surucu.py, tests/test_surucu_2a.py
  - 2b Araştırma adımı başsız: merdiven (benzer, dış tarama) claude CLI ile, çıktı kart bölümlerine, ağ kuralına uyar, ölçüm, sahte claude ile test | sade: Araştırma sohbet açmadan arka planda yapılır. | dosyalar: motor/yolharitasi/surucu.py, motor/yolharitasi/fikir.py, tests/test_surucu_2b.py
- 3 Kart, yerleştirme, koşu | sonra: 2
  - 3a Kart doldur → dogrula → yerlestir zinciri; doğrulama düşerse soru kutuya, test | sade: Plan kendiliğinden haritaya yerleşir; sorun çıkarsa kişiye sorulur. | dosyalar: motor/yolharitasi/surucu.py, tests/test_surucu_3a.py
  - 3b Koşu devri: yerleşen maddeler koşuya, ajan koşuyu JSON durumla izler, test | sade: Plan bitince iş adım adım kendiliğinden yürür. | dosyalar: motor/yolharitasi/surucu.py, motor/yolharitasi/kos.py, tests/test_surucu_3b.py
- 4 Uçtan uca ve belge | sonra: 3
  - 4a Sahte kanal + sahte claude ile "site yap": kutuya soru, cevapla kart yerleşir, koşu ilk maddeyi alır | sade: Sesli komuttan ilk işe kadar bütün yol insansız sınanır. | dosyalar: tests/test_surucu_uctan_uca.py
  - 4b Dış ajan sözleşmesi: komutlar, JSON alanları, hata kodları; README iki dil | sade: Başka bir ajan yh'yi nasıl süreceğini tek sayfadan öğrenir. | dosyalar: skills/yh/reference/surucu.md, docs/TASARIM.md, README.md, README.en.md

## Etki

Sesli asistanın "site yap" ya da "ürün bul, sat" komutu yh ile planlanıp adım adım yürür. F-0056 (kutu) ve F-0057 (dış eylem kapısı) bunun ön koşulu; F-0059 şablonları yeni projelerde soru turunu doğru başlatır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Başlangıç hattı 17 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-133a|MOT-BAS-133a]], [[Başlangıç hattı 17 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-133b|MOT-BAS-133b]], [[Başlangıç hattı 17 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-133|MOT-BAS-133]], [[Başlangıç hattı 17 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-134a|MOT-BAS-134a]], [[Başlangıç hattı 17 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-134b|MOT-BAS-134b]], [[Başlangıç hattı 17 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-134|MOT-BAS-134]], [[Başlangıç hattı 17 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-135a|MOT-BAS-135a]], [[Başlangıç hattı 17 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-135b|MOT-BAS-135b]], [[Başlangıç hattı 17 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-135|MOT-BAS-135]], [[Başlangıç hattı 17 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-136a|MOT-BAS-136a]], [[Başlangıç hattı 17 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-136b|MOT-BAS-136b]], [[Başlangıç hattı 17 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-136|MOT-BAS-136]]
<!-- /yh:baglar -->
