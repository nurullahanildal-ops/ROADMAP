---
tur: fikir
id: F-0084
durum: taslak
kaynak: kisi
tarih: 2026-12-07
boyut: L
---
# F-0084 Vekil: sorular kişi yerine cevaplanır, kişiye yalnız kritik ve düz dilli soru

## Amaç

Kişi yalnız yön verir. İki makinedeki ajanlar birbirine ve kişiye gelen iç soruları kişiymiş gibi, proje amacına göre en mantıklı olana cevaplar. Kişiye yalnız projenin seyrini değiştiren ya da amacın dışına çıkan soru gider; o soru kod bilmeyen birinin anlayacağı düz dille yazılır. Tüm projelerde geçerli.

## Kabul

1. Kişi düzeyi vekil ayarı açıkken her projede iç soru (sıra, yer, test, kapanış, skill, risk, onay turu) kişiye gitmez; vekil kararı olarak gerekçesiyle yazılır.
2. Kişiye giden soru madde kodu, dosya yolu, uzantı, komut ya da kod terimi taşırsa süzgeç reddeder ("düz dille yaz").
3. Bekleyen soru kutusundaki 105 sorudan (yol-haritasi 76, Doublepc 20, BukalemunColors 9) kritik olmayanlar tek geçişte cevaplanır; kalan kritikler düz dile çevrilir.
4. Vekil kararları devir kartında ve `yh yapilanlar`'da "senin yerine verdiğim kararlar" olarak görünür; kişi değiştirirse yeni karar eskisini geçer.
5. Testler, `uvx ruff check .`, `uvx --python 3.12 mypy motor` temiz.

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

- 1 Kişi düzeyi vekil ayarı | sade: `~/.yolharitasi/kisi.toml` `[vekil] acik = true`; projede `[kurallar] profil` yoksa her projede geçerli, proje kendi ayarıyla kapatabilir | dosyalar: motor/yolharitasi/ayar.py, tests/test_ayar.py
- 2 Kritiklik ölçütü | sade: kişiye yalnız proje amacını / kapsamını değiştiren, para / hesap / dışa yayın, gizli bilgi, geri alınamaz silme sorusu gider; gerisi vekil kararı (önceki karar, yoksa öneri), kaynak `vekil`, gerekçesiyle. İç plan soruları (`geri_donussuz` yer / sıra, kapanış, risk, onay turu) vekile düşer | sonra: 1 | dosyalar: motor/yolharitasi/suzgec.py, motor/yolharitasi/bilgi.py, motor/yolharitasi/fikir.py, tests/test_suzgec.py
- 3 Düz dil kapısı | sade: kişiye giden soruda madde kodu, dosya yolu, uzantı, komut, kod terimi varsa süzgeç reddeder; telefon / panel / kutu düz metni gösterir. Kalıp: ne oluyor, neden sana soruyorum, seçenekler | sonra: 2 | dosyalar: motor/yolharitasi/suzgec.py, motor/yolharitasi/kanal.py, tests/test_suzgec.py
- 4 Bekleyen soruları vekil temizler | sade: `yh vekil`: açık `[?]` maddeler ve kutu kayıtları (tüm projeler) tek geçiş; kritik olmayan cevaplanır, kritik olan düz dile çevrilip kalır; koşu her tur başında çağırır (iki makine birbirine gelen soruyu cevaplar) | sonra: 3 | dosyalar: motor/yolharitasi/vekil.py, motor/yolharitasi/cli.py, motor/yolharitasi/kos.py, tests/test_vekil.py
- 5 Claude tarafı talimat | sade: `yh`, `yh-kos`, `yh-fikir` skill'leri ve `yh-isci` ajanı AskUserQuestion'dan önce vekil gibi düşünür, yalnız süzgeç SOR + kritik dediğinde düz dille sorar; küresel `~/.claude/CLAUDE.md`'ye kısa kural (yh olmayan projeler de) | sonra: 2 | dosyalar: skills/, commands/, agents/
- 6 Görünürlük ve geri dönüş | sade: devir kartı ve `yh yapilanlar`'da "senin yerine verdiğim kararlar" kısa listesi; kişi değiştirirse yeni karar eskisini geçer | sonra: 4 | dosyalar: motor/yolharitasi/devir.py, motor/yolharitasi/yapilanlar.py, tests/test_devir.py

## Etki

Kutuda bekleyen 105 soru büyük ölçüde kalkar; koşu iç sorularda durmaz. Kişi yalnız yön değiştiren soruyla karşılaşır. Başka projelerin haritasına (Doublepc, BukalemunColors) vekil cevabı ve küresel CLAUDE.md'ye kural yazılır: kişinin "tüm projelerde" isteği bu onaydır.
