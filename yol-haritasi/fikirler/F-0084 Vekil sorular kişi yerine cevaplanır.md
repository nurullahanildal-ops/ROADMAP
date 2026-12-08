---
tur: fikir
id: F-0084
durum: yerlesti
kaynak: kisi
tarih: 2026-12-07
boyut: L
merdiven: 1
dogrulandi: evet
maddeler: mot-bey-12, mot-bey-12a, mot-bey-12b, mot-bey-12c, mot-bey-13, mot-bey-13a, mot-bey-13b, mot-bey-14, mot-bey-14a, mot-bey-14b
ilerleme: 10/10
uygulandi: 2026-12-08
---
# F-0084 Vekil: sorular kişi yerine cevaplanır, kişiye yalnız kritik ve düz dilli soru

## Amaç

Kişi yalnız yön verir. İki makinedeki ajanlar birbirine ve kişiye gelen iç soruları kişiymiş gibi, proje amacına göre en mantıklı olana cevaplar. Kişiye yalnız projenin seyrini değiştiren ya da amacın dışına çıkan soru gider; o soru kod bilmeyen birinin anlayacağı düz dille yazılır. Tüm projelerde geçerli.

## Kabul

1. Kişi düzeyi vekil ayarı açıkken her projede iç soru (sıra, yer, test, kapanış, skill, risk, onay turu) kişiye gitmez; vekil kararı olarak gerekçesiyle yazılır.
2. Kişiye giden soru madde kodu, dosya yolu, uzantı, komut ya da kod terimi taşırsa süzgeç reddeder ("düz dille yaz").
3. Bekleyen soru kutusundaki 105 sorudan (yol-haritasi 76, Doublepc 20, BukalemunColors 9) kritik olmayanlar tek geçişte cevaplanır; kalan kritikler düz dile çevrilir.
4. Vekil kararları devir kartında ve `yh yapilanlar`'da "senin yerine verdiğim kararlar" olarak görünür; kişi değiştirirse yeni karar eskisini geçer.
5. Sorular her madde geçişinde kontrol edilip cevaplanır; kritik olmayan soruların çoğu sıfır tokenle (motor kodu) kapanır, model yalnız önerisiz sorularda ve en ucuz kademede çağrılır; geçiş başına token ölçülür.
6. Testler, `uvx ruff check .`, `uvx --python 3.12 mypy motor` temiz.

## Boyut gerekçesi

L: süzgeç ölçütü, kişi düzeyi ayar, dil kapısı, yeni `yh vekil` geçişi, skill / ajan talimatları ve devir görünümü; birden çok modül + test.

## İç tarama

- MOT-BEY-1b soru süzgeci: CEVAP / OTONOM / SOR (`motor/yolharitasi/suzgec.py`: `suz`, `_her_zaman_sor`, `_soru_denetle`, `kutuya_yaz`).
- MOT-KOS-97 soru kutusu: `~/.yolharitasi/kutu.jsonl` (`kutu.py`), telefon kanalı `kanal.py`.
- F-0057 tam otonom profil (MOT-KOS-100 / 101, 8/8 bitti): `ayar.py` `TAM_OTONOM`, `TAM_OTONOM_SOR`. Proje başına; hiçbir projede açık değil.
- Soruların çoğunun kaynağı `fikir.py` yer kapısı ("Yeni maddelerde yer / sıra … Ne yapılsın?"): `geri_donussuz=True` ile süzgeçten geçiyor, bu bayrak otonom profili de atlıyor. Aynı bayrak `hat.py` kapanış, `onaytur.py`, `sonmadde.py`, `bulgular.py` sorularında.
- Ekip kipi (§31): iki makine aynı haritayı git ile paylaşır; `[?]` madde iki makinede görünür, hangisi önce görürse cevaplayabilir.

## Dış tarama

Merdiven 1. basamakta durdu: iş iç davranış; altyapı (süzgeç, karar hafızası, kutu, profil) hazır. Dış depo gerekmiyor.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer`: "soru süzgeci otonom cevap" → MOT-BEY-1b, MOT-BAS-134a; "kişiye soru kritik" / "düz dil soru" → MOT-KOS-97; "tüm projelerde" → MOT-DZN-5. Kopya yok; bu fikir onların üstüne kurulur.
- `yh proje coz`: hedef motor bulunamadı; olağan akış.

## Seçilen yol

Kendimiz: var olan süzgeç ve karar hafızasına kişi düzeyi "vekil" ayarı, kritiklik ölçütü ve düz dil kapısı eklenir; bekleyen sorular `yh vekil` ile temizlenir; Claude tarafı (skill + işçi ajan + küresel CLAUDE.md) aynı kuralı uygular. Kişi kararı: soru açılmadı, kişi "en iyisini yapay zekâ bilir, gerekmedikçe sorma" dedi.

## Neden hazırı değil

Süzgeç ve karar hafızası projeye özgü; eksik olan küresel açma, kritiklik ölçütü ve dil kapısı. Küçük ve iç.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: MOT-BEY

- 1 Kural: kim karar verir, kime ne sorulur
  - 1a Kişi düzeyi vekil ayarı | sade: `~/.yolharitasi/kisi.toml` `[vekil] acik = true`; projede `[kurallar] profil` yoksa her projede geçerli, proje kendi ayarıyla kapatabilir | dosyalar: motor/yolharitasi/ayar.py, tests/test_ayar.py
  - 1b Kritiklik ölçütü | sade: kişiye yalnız proje amacını / kapsamını değiştiren, para / hesap / dışa yayın, gizli bilgi, geri alınamaz silme sorusu gider; gerisi vekil kararı (önceki karar, yoksa öneri), kaynak `vekil`, gerekçesiyle; iç plan soruları (`geri_donussuz` yer / sıra, kapanış, risk, onay turu) vekile düşer | sonra: 1a | dosyalar: motor/yolharitasi/suzgec.py, motor/yolharitasi/bilgi.py, motor/yolharitasi/fikir.py, tests/test_suzgec.py
  - 1c Düz dil kapısı | sade: kişiye giden soruda madde kodu, dosya yolu, uzantı, komut, kod terimi varsa süzgeç reddeder; telefon / panel / kutu düz metni gösterir; kalıp: ne oluyor, neden sana soruyorum, seçenekler | sonra: 1b | dosyalar: motor/yolharitasi/suzgec.py, motor/yolharitasi/kanal.py, tests/test_suzgec.py
- 2 Bekleyen soruları vekil cevaplar | sonra: 1
  - 2a `yh vekil` geçişi | sade: açık `[?]` maddeler ve kutu kayıtları (tüm projeler) tek geçiş; kritik olmayan cevaplanır, kritik olan düz dile çevrilip kalır; ilk koşuda bekleyen 105 soru temizlenir | dosyalar: motor/yolharitasi/vekil.py, motor/yolharitasi/cli.py, tests/test_vekil.py
  - 2b Her madde geçişinde en az tokenle vekil | sade: sürücü her madde geçişinde bekleyen soruları (iki makine, ortak harita) tarar; katman 1 sıfır token: önceki karar ya da öneri varsa ve soru kritik değilse motor kodu cevaplar, model çağrılmaz; katman 2: yalnız önerisiz karar sorusu en ucuz modele (Haiku, düşük efor) gider, girdi yalnız soru + seçenekler + proje amacı, dosya okunmaz; katman 3: kritik soru kişiye düz dille; geçiş başına harcanan token olaya yazılır | sonra: 2a | dosyalar: motor/yolharitasi/vekil.py, motor/yolharitasi/surucu.py, motor/yolharitasi/kos.py, tests/test_vekil.py
- 3 Claude tarafı ve görünürlük | sonra: 1
  - 3a Skill, ajan ve küresel kural | sade: `yh`, `yh-kos`, `yh-fikir` skill'leri ve `yh-isci` ajanı AskUserQuestion'dan önce vekil gibi düşünür, yalnız süzgeç SOR + kritik dediğinde düz dille sorar; küresel `~/.claude/CLAUDE.md`'ye kısa kural (yh olmayan projeler de) | dosyalar: skills/, commands/, agents/
  - 3b Senin yerine verdiğim kararlar | sade: devir kartı ve `yh yapilanlar`'da vekil kararlarının kısa listesi; kişi değiştirirse yeni karar eskisini geçer | sonra: 3a | dosyalar: motor/yolharitasi/devir.py, motor/yolharitasi/yapilanlar.py, tests/test_devir.py

## Etki

Kutuda bekleyen 105 soru büyük ölçüde kalkar; koşu iç sorularda durmaz. Kişi yalnız yön değiştiren soruyla karşılaşır. Başka projelerin haritasına (Doublepc, BukalemunColors) vekil cevabı ve küresel CLAUDE.md'ye kural yazılır: kişinin "tüm projelerde" isteği bu onaydır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Beyin ve devir 3 — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-12a|MOT-BEY-12a]], [[Beyin ve devir 3 — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-12b|MOT-BEY-12b]], [[Beyin ve devir 3 — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-12c|MOT-BEY-12c]], [[Beyin ve devir 3 — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-12|MOT-BEY-12]], [[Beyin ve devir 3 — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-13a|MOT-BEY-13a]], [[Beyin ve devir 3 — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-13b|MOT-BEY-13b]], [[Beyin ve devir 3 — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-13|MOT-BEY-13]], [[Beyin ve devir 3 — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-14a|MOT-BEY-14a]], [[Beyin ve devir 3 — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-14b|MOT-BEY-14b]], [[Beyin ve devir 3 — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı#^mot-bey-14|MOT-BEY-14]]
<!-- /yh:baglar -->
