# Fikir hattı (hazırı yeniden yazma)

`yh fikir "başlık" [--boyut S|M|L|XL] [--kaynak kisi|ajan]` → kart `fikirler/F-NNNN …md`. Merdiven, ilk tutan basamakta dur:

0. Gerekli mi? Amaca / kilometre taşına bağlanmıyorsa `yh fikir havuz F-NNNN`.
1. Projede var mı? `yh sor benzer "<metin>"`, kod araması. Varsa yeni yapı açma, mevcut maddeye bağla.
2. Kurulu bağımlılık / platform yapıyor mu?
3. Hazır açık kaynak: S ≥ 2, M 3–5, L/XL 5+ depo. Her depoya karar: kullan / uyarla / ilham / reddet. Kodları indirme; yalnız
   README / API. "uyarla" için indirmeyi kişiye sor.
   Liste kaynağı: serbest arama yerine önce derlenmiş dizin (az token): `awesome` listeleri (konu başına, ör. `awesome-<konu>`) ve
   `public-apis` (hazır API). Listeden çıkan aday yine tek tek GitHub'dan doğrulanır; listede geçmek kanıt sayılmaz.
4. L/XL ve kapalı benzer program varsa tersine mühendislik **önerisi** (her zaman kişiye sorulur; yalnız yasal kopya, kod kopyalanmaz).
5. Ancak sonra (önce `build-your-own-x` listesinde aynı şeyin yapım rehberi var mı bak: ilham / yöntem kaynağı, kod kopyalanmaz)
   en küçük yeni yapı + "Neden hazırı değil" gerekçesi.

Durulan basamak kartın ön bilgisine `merdiven: N` yazılır; 0–2'de dış tarama (depo sayısı) gerekmez. `[arastirma] ag = kapali`
iken de gerekmez: `Dış tarama` bölümüne "ağ kapalı, yapılmadı" yazılır, depo hafızadan yazılmaz; kart iç taramayla kanıtlanır
ama doğrulanmamış sayılır (yerleştirme kişi onayına düşer, ağ açılınca yeniden `dogrula`).
Dış tarama notunda her aday için `liste kaynağı` yazılır (`awesome-<konu>` / `public-apis` / `build-your-own-x` / `serbest`).

Kartı doldur (Amaç, Kabul, Boyut gerekçesi, İç tarama, Dış tarama tablosu `| depo | yıldız | son güncelleme | lisans | dil | uyum |
karar | not |`, Sorgular, Seçilen yol, Lisans, Yapı taslağı `alan: KAT-ALAN` + `- 1 başlık` / `  - 1a …`, Etki). Sorgulara proje kodu
ya da kişisel bilgi koyma.

Taslak satırı ekleri (MOT-BAS-110): `| sade: …` · `| dosyalar: a.py, b/` (kesin liste: paralel seçim ve yazma sınırı;
listesi olmayan alt madde üst satırınkini alır) ·
`| sonra: 1a, 2` (açık sıra) · `| paralel` (kardeş sırası yok). Alt maddeler varsayılan olarak bir önceki kardeşi bekler:
dosyaları ayrı iki iş bağımsız değildir. Paralellik dallardan gelir: işi dosya sahipliğine göre üst maddelere (şerit) böl,
dalın içi sıralı kalsın. `yh fikir yerlestir` dal başına eş zamanlı ajan ve hızlanmayı söyler; eşik altıysa
uyarır (`yh kos plan --serit F-NNNN` ayrıntı). Sıcak dosya (dalda ≥ 3 iş) için toplama maddesi önerisine uy. `dogrula` olmayan / soyuna / döngülü başvuruyu eksik sayar.

**Alt-dal (atomik teslimat paketi) kuralı:** Her alt dal (`- 1 …` üst maddesi) en fazla **3–6 iç adım** içerir, zorunlu `teslimat_kapisi:: <test komutu>` taşır ve tek sıcak dalda (`yh/dal/<ALT-DAL>`) yürür. 6'dan fazla iç adım çıkıyorsa yerleştirme öncesinde 2 sıralı alt dala bölünür. `[kos] yurutme_kipi = "alt_dal"` açıkken aktif alt dal bitmeden araya giren fikirler sırayı bölmez.

Sonra `yh fikir dogrula F-NNNN` (depolar GitHub'dan doğrulanır; uydurma depo yakalanır) ve
`yh fikir yerlestir F-NNNN` (kişinin fikri otomatik yerleşir; ajan önerisi kişiye gider).

Plan mode (`/yh-fikir`): benzer araması, merdiven ve soru turu plan mode'da salt okunur yürür; kart, karar ve yerleştirme
yazımı `ExitPlanMode` onayından sonra yapılır. Onay yoksa harita ve fikir kartı değişmez.

Çok işli not: bağımsız her iş ayrı fikir kartı ya da var olan maddeye ek olur (`benzer` karar verir). Bölme kişiye tek soru
(`böl` önerilen / `tek fikir`); iş başına soru açılmaz. Onaydan sonra her iş kendi merdivenini yürür.

Öneri listesi (merdivenden sonra, sorudan önce): kişiye önce araştırma sonuçları (basamak başına tek satır bulgu) ve sıralı
öneriler (en çok 5; `kullan` / `uyarla` / `kendimiz`, her biri bulgudan tek satır gerekçeli, önerilen önde) numaralı liste olarak
gösterilir; sonra tek seçim sorusu (çoklu seçim). Tek öneri ya da tek yönlü kararda soru açılmaz. Süzgeç `--konu fikir`.

Soru turu (öneri seçiminden sonra): yalnız seçilen önerilerin açık bıraktığı amaç / kabul / boyut / alan / öncelik (ve `uyarla` ise
lisans + indirme onayı) için en çok 4 soru, her biri en çok 3 seçenek; her biri `yh sor --kisiye "…" --konu fikir` süzgecinden geçer
(madde gerekmez, hiçbir madde `[?]` olmaz). CEVAP / OTONOM sorulmaz; SOR gelenler tek turda sorulur, cevap (onaydan sonra)
`yh karar "<soru>" --cevap "…" --konu fikir`.
