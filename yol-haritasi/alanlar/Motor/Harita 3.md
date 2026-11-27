---
tur: alan
kategori: "[[Motor]]"
kod: MOT-HRT
---
# Harita (3. parça)

- [x] **5d** Kokpit Devir satırı bayat: son devir kartından sonra iş kapandıysa eski /yh komutunu gösterme [id:: mot-hrt-5d] ^mot-hrt-5d
  - ust:: mot-hrt-5
  - kabul:: haritaveri._son_devir 'bayat' alanı verir (devir olayı zamanı son bitti olayından eskiyse ya da kartın Yaz satırındaki kimlik [x] ise); kokpit bayatsa 'Devir' yerine 'Sürdür: /yh <şimdiki ya da sıradaki kimlik>' yazar, eski kartı tarihiyle soluk gösterir; bayat değilse bugünkü gibi; test: bayat / taze iki durum
  - boyut:: S
  - efor:: sonnet-medium
  - oncelik:: P0
  - dosyalar:: motor/yolharitasi/haritaveri.py, harita/kokpit.js, tests/test_haritaveri.py
  - sade:: Kokpitteki Devir satırı eski kalmasın, şu anki sürdürme komutunu göstersin
  - bulundu:: mot-hrt-4a
  - kanit:: test 583/583
- [ ] **6** Metro görünümü: yol şeritlerinin yerine metro haritası, istasyonlarda kod değil düz Türkçe açıklama [id:: mot-hrt-6] ^mot-hrt-6
  - kabul:: yol_listesi her maddeye sade ve ana dal ekler; her yan dal bir hat ('N. parça' birleşik), istasyon = üst madde; durum renk + işaret (✓ ◐ ? ! ○); Buradasın iğnesi; biten hat katlı; tıklayınca çekmecede alt adımlar düz Türkçe; etiket sade, yoksa temizlenmiş başlık italik; 'Kodları göster' anahtarı, kod varsayılan gizli; örnek çalışan sayfa: C:/Users/USER/AppData/Local/Temp/claude/6d682fdf6c42ab59/f9c5cb20-4d9d-4a50-a721-77c0c8e4a945/scratchpad/metro (uret.py, sablon.html); node testi
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P0
  - dosyalar:: motor/yolharitasi/haritaveri.py, harita/kokpit.js, harita/harita.html, tests/test_harita_metro.py
  - sade:: Harita metro gibi çizilir; her durakta o işin ne için yapıldığı Türkçe yazar
- [ ] **7** Her madde düz Türkçe açıklamayla kaydedilir: yh ekle sade ister, dogrula eksik açıklamayı uyarır [id:: mot-hrt-7] ^mot-hrt-7
  - kabul:: yh ekle --sade yoksa reddeder ve nasıl yazılacağını söyler; plan yazan akışlar (fikir, plan, kos BÖL paketi şablonu) her yeni maddeye --sade verir; yh dogrula sade eksik madde sayısını uyarır; gece commit mesajı ve devir kartında önce düz açıklama, sonra kod; test
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P0
  - sade:: Yeni her işin yanına kod bilmeyenin anlayacağı bir cümle yazılması zorunlu olur
- [ ] **8** Eksik düz Türkçe açıklamaları doldur: 240 madde ve her hat için bir amaç cümlesi [id:: mot-hrt-8] ^mot-hrt-8
  - kabul:: sade'si olmayan her maddeye yh ayarla <ID> sade ile tek cümle (≤ 90 karakter): ne işe yarar, kod ve dosya adı yok, kod bilmeyen anlar; her yan dal (alan notu) için bir cümle amaç; sonunda yh dogrula sade uyarısı 0; örnek 10 madde kişiye sorulur (yh sor)
  - boyut:: L
  - efor:: sonnet-medium
  - oncelik:: P1
  - sade:: Var olan bütün işlere kod bilmeyenin anlayacağı açıklama yazılır
