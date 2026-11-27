---
tur: fikir
id: F-0013
durum: yerlesti
kaynak: kisi
tarih: 2026-11-27
boyut: M
merdiven: 1
dogrulandi: evet
maddeler: mot-bey-6, mot-bey-6a, mot-bey-6b, mot-bey-6c, mot-bey-6d, mot-bey-6e
ilerleme: 6/6
uygulandi: 2026-11-27
---
# F-0013 Hatadan derse otomatik: tekrar eden ret ders olur, paket dersi taşır

## Amaç

Yolda çıkan hata bir kez yaşansın: aynı hata tekrar edince ders olur, ders sonraki işin paketine girer, harita tekrar eden hataları sayısıyla gösterir. Boşa giden tur ve token azalır. Kişi seçimi: K-0075.

## Kabul

- Kalıp ve sayaç: `bitti_reddi` ve `sorun` olaylarında neden kalıba indirgenir (sayı, kimlik, yol atılır). Aynı kalıp 3. kez görülünce `hafiza/` altında `taslak` işaretli ders açılır: belirti ret metni, sayısı ve örnek maddeler; sebep ve çözüm boş. Olay yazılır (test).
- Taslak dersin dolması: `/yh` ve kos turunda taslak ders varsa önce onun doldurulması istenir. Dolmayan ders `taslak` kalır ve haritada görünür (test).
- Süreç dersi pakete: dosyaya bağlı olmayan dersler (`etiket: surec` ya da kaynağı ret kalıbı) her kos paketinde en çok 2 satır olarak taşınır. Dosya dersleri bugünkü gibi kalır (test).
- Sorun kapanışında ders: `yh kapat` dersiz kapanırsa "ders gerekli mi?" uyarısı verir; aynı tür sorun 2. kez kapanıyorsa ders önerir. Engellemez (test).
- Harita verisi: tekrar eden kalıplar (kalıp, sayı, ilk ve son tarih, bağlı ders) harita verisine girer; MOT-HRT-1b bunu okur (test).
- Geçmiş: günlükteki 36 ret bir kez taranır, 3+ tekrar eden kalıplar için taslak ders açılır; kuru koşu çıktısı kişiye gösterilir (test).

## Boyut gerekçesi

M. Olay günlüğü, ders yazıcı, paket ders yolu ve sorun kapanışının ders alanı hazır. Yeni olanlar: kalıp indirgeme, sayaç, süreç dersi etiketi ve iki uyarı.

## İç tarama

- `islem.py` 157–170: `bitti_reddi` olayı ret nedeniyle yazılıyor. Günlükte 36 ret var; 22 tanesi "kanıt tanınmadı" (19 tanesi 2026-11-27).
- `kos.py` 483–502: paket, maddenin dosyalarına göre en çok 3 ders taşıyor (`katman.dersler`). Kanıt biçimi gibi dosyaya bağlı olmayan süreç dersleri pakete hiç girmiyor; tekrarın olası sebebi bu.
- `islem.kapat(…, ders="")`: ders isteğe bağlı. 22 sorun kapanışının hiçbirinde ders bağı yok.
- `bilgi.ders_yaz`: Belirti / Sebep / Çözüm / Nasıl yakalanır şablonu hazır.
- `hafiza/` 17 ders var. "Kanıtta dosya yolu boşluk içeremez" kanıt biçimiyle ilgili, ama tekrarı durdurmamış.
- `.claude/agents/yh-isci.md` korunan yol; ders oraya yazılmaz, paket üstünden taşınır.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

Merdiven 1'de durdu: olay günlüğü, ders yazıcı ve paket ders yolu projede var. Dış tarama gerekmez; ağ taraması yapılmadı.

## Sorgular

- iç: `bitti_reddi` neden sayımı, `sorun_kapandi` ders alanı sayımı; `dersler`, `ders_yaz`, `kapat` kod araması.

## Seçilen yol

Var olan olay ve ders yollarına sayaç, kalıp ve süreç etiketi eklenir. Yeni dosya biçimi yok.

## Neden hazırı değil

Genel hata izleyiciler yh'nin kanıt reddini ve paket akışını bilmez. İş projenin kendi olaylarında.

## Lisans

Yeni dış bağımlılık yok; yalnız standart kitaplık.

## Yapı taslağı

alan: MOT-BEY

- 1 Hatadan derse otomatik: tekrar eden ret ders olur, paket dersi taşır (F-0013) | sade: Aynı hata tekrar edince ders yazılır ve sonraki işe hatırlatılır
  - 1a Kalıp ve sayaç: ret ve sorun nedenleri kalıba indirgenir (sayı, kimlik, yol atılır); 3. tekrarda taslak ders ve olay (test) | sade: Aynı hatanın kaçıncı kez yaşandığı sayılır, üçüncüde ders açılır
  - 1b Taslak dersin dolması: yh ve kos turunda taslak ders varsa önce doldurulur; dolmayan taslak işaretli kalır (test) | sade: Açılan dersin sebebi ve çözümü ilk fırsatta yazılır
  - 1c Süreç dersi pakete: dosyaya bağlı olmayan dersler her kos paketinde en çok 2 satır (test) | sade: Dosyayla ilgili olmayan dersler de her işe hatırlatılır
  - 1d Sorun kapanışında ders: dersiz kapanışta uyarı; aynı tür 2. kez kapanıyorsa ders önerisi; engellemez (test) | sade: Sorun kapanırken ders gerekip gerekmediği sorulur
  - 1e Harita verisi ve geçmiş: tekrar eden kalıplar harita verisine girer; günlükteki 36 ret bir kez taranır, kuru koşu kişiye (test) | sade: Haritada tekrar eden hatalar sayısıyla görünür, eski hatalar da taranır

## Etki

- Kos paketi en çok 2 satır büyür.
- `yh kapat` uyarı verir ama engellemez.
- `hafiza/` altına taslak dersler düşer.
- MOT-HRT-1b "yolda çıkan hatalar" kutusu bu veriyi okur.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-6a|MOT-BEY-6a]], [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-6b|MOT-BEY-6b]], [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-6c|MOT-BEY-6c]], [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-6d|MOT-BEY-6d]], [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-6e|MOT-BEY-6e]], [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-6|MOT-BEY-6]]
<!-- /yh:baglar -->
