---
tur: alan
kategori: "[[Motor]]"
kod: MOT-HRT
---
# Harita (3. parça)

Amaç: Projenin her ayrıntısını tek panelde görmek: nerede kaldık, sırada ne var.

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
- [x] **6** Metro görünümü: yol şeritlerinin yerine metro haritası, istasyonlarda kod değil düz Türkçe açıklama [id:: mot-hrt-6] ^mot-hrt-6
  - kabul:: Hedef VS Code eklentisi (webview); tarayıcı yalnız yedek. yol_listesi her maddeye sade ve ana dal ekler; her yan dal bir hat ('N. parça' birleşik), istasyon = üst madde; durum renk + işaret (✓ ◐ ? ! ○); Buradasın iğnesi; biten hat katlı; tıklayınca çekmecede alt adımlar düz Türkçe, notu VS Code'da açma (3b mesajı); etiket sade, yoksa temizlenmiş başlık italik; 'Kodları göster' anahtarı, kod varsayılan gizli; renkler VS Code tema değişkenlerinden (açık/koyu/yüksek karşıtlık), dar panelde hat alt satıra kırılır; örnek sayfa: C:/Users/USER/AppData/Local/Temp/claude/6d682fdf6c42ab59/f9c5cb20-4d9d-4a50-a721-77c0c8e4a945/scratchpad/metro (uret.py, sablon.html; sabit lacivert renkleri tema değişkenine çevir); node testi
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P0
  - dosyalar:: motor/yolharitasi/haritaveri.py, harita/kokpit.js, harita/harita.html, tests/test_harita_metro.py
  - sade:: Harita metro gibi çizilir; her durakta o işin ne için yapıldığı Türkçe yazar
  - kanit:: yol_listesi sade+ana; kokpit.js metroHtml/metroCekmeceHtml; harita.html metro+Kodları göster; tests/test_harita_metro.py 8 test; tam suite 609 OK, ruff+mypy temiz
- [x] **7** Her madde düz Türkçe açıklamayla kaydedilir: yh ekle sade ister, dogrula eksik açıklamayı uyarır [id:: mot-hrt-7] ^mot-hrt-7
  - kabul:: yh ekle --sade yoksa reddeder ve nasıl yazılacağını söyler; plan yazan akışlar (fikir, plan, kos BÖL paketi şablonu) her yeni maddeye --sade verir; yh dogrula sade eksik madde sayısını uyarır; gece commit mesajı ve devir kartında önce düz açıklama, sonra kod; test
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P0
  - sade:: Yeni her işin yanına kod bilmeyenin anlayacağı bir cümle yazılması zorunlu olur
  - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
  - kanit:: test 612/612 OK; ruff+mypy temiz; yh ekle --sade zorunlu (ret+yönerge), dogrula sade eksik uyarısı, BÖL şablonu, gece commit ve devir kartı sade önde
- [x] **8** Eksik düz Türkçe açıklamaları doldur: 240 madde ve her hat için bir amaç cümlesi [id:: mot-hrt-8] ^mot-hrt-8
  - kabul:: sade'si olmayan her maddeye yh ayarla <ID> sade ile tek cümle (≤ 90 karakter): ne işe yarar, kod ve dosya adı yok, kod bilmeyen anlar; her yan dal (alan notu) için bir cümle amaç; sonunda yh dogrula sade uyarısı 0; örnek 10 madde kişiye sorulur (yh sor)
  - boyut:: L
  - efor:: sonnet-medium
  - oncelik:: P1
  - sade:: Var olan bütün işlere kod bilmeyenin anlayacağı açıklama yazılır
  - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
- [x] **9** Etkinlik çubuğunda yh simgesi: kenar panelinde kısa kokpit, tıklayınca tam metro haritası [id:: mot-hrt-9] ^mot-hrt-9
  - kabul:: package.json viewsContainers.activitybar + views (webview view); kenar görünümü: yüzde, şu anki iş (düz Türkçe), senden beklenen sayısı, sıradaki 3 iş; 'Haritayı aç' düğmesi tam paneli açar; tema uyumlu; sahte vscode ile node testi
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P1
  - dosyalar:: eklenti/yh-harita/extension.js, eklenti/yh-harita/package.json, eklenti/yh-harita/yh.svg, tests/test_harita_kenar.py
  - sade:: VS Code'un sol çubuğunda yh simgesi olur; tıklayınca projenin durumu kısaca görünür
  - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
  - kanit:: test: 624 test OK (tests/test_harita_kenar.py: package.json activitybar+views, sahte vscode ile kenar görünümü yüzde/şu anki iş/senden beklenen/sıradaki 3/Haritayı aç/CSP/tema); ruff temiz
- [x] **10** Dosya adları Türkçe açıklamalı: alan, karar ve fikir notları işin amacıyla adlandırılır, bağlantılar bozulmaz [id:: mot-hrt-10] [dependsOn:: mot-hrt-8] ^mot-hrt-10
  - kabul:: alan notu adı '<hat adı> — <amaç cümlesi>' (parça notunda '<hat> <n> — <amaç>'), karar ve fikir notu adı düz Türkçe, kod (MOT-KOS-4 gibi) ad içinde yok, kesme kelime sınırında, sonda yarım parantez ya da noktalama yok, Windows yol sınırı içinde; yeniden adlandırma yh komutuyla: `[[bağlantılar]]`, ^çapa yolları, agac.json, Harita.canvas, paket 'not:' satırları güncellenir; yh dogrula kırık bağlantı 0; mevcut notlar tek seferde taşınır (git mv ile geçmiş korunur); test
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P1
  - sade:: Not dosyalarının adından ne için yazıldığı anlaşılır; kod bilmeyen de bulur
  - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
  - kanit:: test 661/661; yh adlandir --toplu --uygula: 99 not git mv ile taşındı, 96 dosyada bağlantı güncellendi; yh dogrula 0 hata, kırık bağlantı 0; ruff ve mypy temiz
- [x] **11** Webview eklenti kuralları: CSP ve nonce, tema değişkenleri, durum saklama, dar panel [id:: mot-hrt-11] ^mot-hrt-11
  - kabul:: webview HTML'i Content-Security-Policy (default-src 'none'; betik yalnız nonce; stil cspSource) taşır, yerel dosyalar asWebviewUri + localResourceRoots; renk ve yazı tipi --vscode-* değişkenleriyle (tarayıcı yedeğinde aynı değişkenlere geri dönüş değeri); body.vscode-light / vscode-dark / vscode-high-contrast doğru görünür; açık hatlar, Kodları göster, kaydırma vscode.setState ile saklanır; 400 px genişlikte yatay taşma yok; sahte vscode ile node testi
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P0
  - dosyalar:: eklenti/yh-harita/extension.js, eklenti/yh-harita/package.json, harita/harita.html, harita/kokpit.js, tests/test_harita_webview.py
  - sade:: Harita VS Code içinde güvenli çalışır, temaya uyar, açılınca yerini hatırlar
  - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
  - kanit:: tests/test_harita_webview.py 6 test geçti (CSP default-src none + nonce, asWebviewUri/localResourceRoots, --vscode-* yedekli, setState açık hat/kod/kaydırma, dar panel kuralları); tam takım 618 test OK, ruff ve mypy temiz. Gerçek tarayıcıda 400 px görsel doğrulama yapılmadı (yalnız CSS kural denetimi)
