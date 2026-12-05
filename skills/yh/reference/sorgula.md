# sorgula (F-0009, TASARIM §27)

Amaç: yanlış kararı, projeyi yanlış yönlendiren markdown'ı ve eksik soruyu kod yazılmadan bulmak.

| komut | iş | durum |
|---|---|---|
| `yh sorgula tara` | motor taraması, 11 geçiş (A–K), jeton harcamaz; A çelişen karar · B kod↔karar · C CLAUDE.md↔harita · D amaçsız madde · E test edilemez kabul · F yinelenen madde · G bayat bağ · H ters kilometre bağı · I denemesiz riskli karar · J TASARIM §3 ağacı / Durum satırı↔gerçek dizin · K çürüyen varsayıma dayanan karar / madde; en çok 50 bulgu + taşan sayısı | var |
| `yh sorgula yarim` | takma ad (K-0168; ana giriş `yh yarim mimari` → `backend` → `yapi`): yarım proje modu (1d): `yh yarim agac --uygula` (2d) yapılmışsa MOT-BAS-10'un 3 sorusu: mimari (10a) · backend (10b) · dosya yapısı (10c); bulgular `mercek: yarim`, kanıtsız düşer; ağaç yoksa çalışmaz |
| `yh sorgula paket [--ajan]` | ≤ 4 KB anlam paketi; `--ajan` ile alt ajan istemi | var |
| `yh sorgula bulgu [--dosya f] [--ikinci f]` | ajan çıktısını süz, kaydet; sıfır bulguda bir kez `YENİDEN BAK` | var |
| `yh sorgula uygula [--cevap "S-xxxxxx=öneri\|koru\|atla\|<metin>"]` | mekanik yama (G: bozuk bağ silinir); anlam bulguları Etki × Belirsizlik puanıyla en çok 5 soru, önerili seçenekle; cevap `kisi` kaynaklı karar olur (`yerine`), düzeltme gerekiyorsa `bulundu::` bağlı madde açılır; cevapsız karar yazılmaz | var |
| `yh sorgula durum` | kayıttaki bulgular, önem başına; `belirsiz` listesi boş değilse sayısı | var |
| `yh sorgula --taze <kart>` | bağlamsız gözden geçirme istemi (MOT-SRG-10a, F-0038): yalnız kart + atıf verdiği dosyalar (`[[not]]`, `[ad](yol)`, `` `yol` ``; yolsuz ad depoda tekse), satır numaralı, dosya başına ≤ 8 KB, en çok 10 atıf; sohbet ve `_durum/` girmez; rubrikler `reference/rubrik/` (anlaşılırlık, eksik varsayım, uygulamaya hazırlık); çıktı `sorgula bulgu` JSON biçimi | var |
| `yh sorgula bulgu --taze <kart> [--dosya X]` | taze alt ajan sonucunu alır (MOT-SRG-10b): rubrik mercekli, kanıtlı (`dosya:satır`, `_durum/` dışı) bulgu kalır; aynı bulgu (kararlı no ya da aynı satır + örtüşen özet) bir kez, önem çakışırsa yüksek olan; tamamı `_durum/taze/<kart>.json`, yenileri sorgu kaydına (`kaynak: taze`, `uygula` sorusu olur); sohbete kısa özet (en çok 5 bulgu) + dosya yolu | var |
| `yh sorgula kayma [--cevap "KY-xxxxxx=belge\|kod\|koru"]` | belge ↔ kod kayma raporu (MOT-SRG-10c): geçiş J taraması, önceki raporla kıyas (yeni / süren / kapanan); cevapsız her fark için "belge mi yanlış, kod mu eksik?" sorusu (en çok 5); cevaplı fark yeniden sorulmaz, fark kapanınca cevabı düşer; kayıt `_durum/kayma.json`; son rapordan 7 gün geçince kanca yeniden önerir | var |

- Kayıt: `_durum/sorgu.json`. Önem: KRİTİK, YÜKSEK, ORTA, DÜŞÜK. Her bulgu `dosya:satır` kanıtı taşır; kanıtsız düşer.
- Güven (MOT-DVR-14a): ajan bulgusu `guven` 0–100 taşır; güven eşiği 80. Altı (ya da okunamayan değer) sorun açmaz, soru olmaz: `_durum/sorgu.json` `belirsiz` listesine yazılır, sayısı `yh sorgula durum`da görünür. Aynı bulgu sonra eşik üstü gelirse listeden çıkar. Alan hiç yoksa bulgu geçer.
- Mercekler: amaç ↔ karar, ön-ölüm, yük taşıyan varsayım. Alt ajan salt okur, yazmaz, soru sormaz.
- Yük taşıyan seçim: projenin ADR / karar belgeleri girer (`adr/`, `decisions/`, `kararlar/` klasörü ya da `adr-001.md`; proje çapında yh kararı kadar puan). Durumu superseded / deprecated / rejected olan belge girmez. `hat:: yarim` adımları (yh'nin kendi iş adımı, projenin kararı değil) girmez.
- Plan mode: inceleme salt okuma; yazım onaydan sonra.

## Tetikleme (MOT-SRG-1f)

- Hat: `sorgu` aşaması `duzen` ile `kapanis` arasında (`yh hat sorgu`: durum + sıradaki adım). Kısa (sonradan dal) hatta yok.
- Kapanış engeli: cevapsız KRİTİK bulgu varken `yh hat kapanis` engel verir, kod kapısı açılmaz.
- Kanca (Stop): son taramadan beri 25 yaprak bitince ya da bir kilometre taşı tamamlanınca `yh sorgula tara` önerilir.
- Kos: cevapsız KRİTİK bulgu varken `yh kos sonraki` `DUR sorgu: …` verir; `yh sorgula uygula` ile cevaplanınca sürer.

## Varsayım kaydı (F-0047, MOT-SRG-11a)

- `yh varsayim ekle "<metin>" --test "<en ucuz test>" [--dayanan K-NNNN|<ID>]`: kimlik `V-NNNN`, durum açık; kayıt
  `_durum/varsayimlar.json`. Aynı metinli açık varsayım çoğalmaz, dayananları birleşir.
- `yh varsayim sonuc V-NNNN dogrulandi|curudu --kanit "…"`: kanıtsız (boş, `…`, `yok`) sonuç reddedilir, durum değişmez.
  Doğrulanan varsayım sonradan çürüyebilir; önceki sonuç geçmişte kalır. `yh varsayim liste` hepsini yazar.
- Sorgula bağlantısı (MOT-SRG-11b): `yh sorgula bulgu` varsayım merceği bulgusunu kayda düşürür; bulgu no ya da aynı metin
  ikinci varsayım açmaz, yeni dayananlar birleşir; test bulgunun önerisidir. Çürüyen varsayımın dayandığı karar / madde
  `yh sorgula tara` K geçişinde YÜKSEK bulgu olur (yerine geçilmiş karar atlanır).
- `yh sor varsayimlar`: açık varsayımlar kısa liste, en eski önce, ≤ 1 KB; sığmayan sayıyla anılır (11c).
