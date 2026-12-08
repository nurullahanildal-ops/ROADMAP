---
tur: fikir
id: F-0079
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
boyut: L
oncelik: hemen
merdiven: 3
dogrulandi: hayir
maddeler: eko-kpt-1, eko-kpt-1a, eko-kpt-2, eko-kpt-2a, eko-kpt-2b, eko-kpt-3, eko-kpt-3a, eko-kpt-3b, eko-kpt-4, eko-kpt-4a, eko-kpt-4b, eko-kpt-5, eko-kpt-5a, eko-kpt-5b, eko-kpt-6, eko-kpt-6a, eko-kpt-6b, eko-kpt-7, eko-kpt-7a, eko-kpt-8, eko-kpt-8a
ilerleme: 21/21
uygulandi: 2026-12-08
---
# F-0079 FAZ 7 Profesyonel kokpit: 12 sekme, panel yerleşimi, dosya merkezi, ajan çıktıları

## Amaç

12 sekmeli, panel yerleşimli, iki makineyi canlı gösteren, dosyaları ve ajan çıktılarını tek tıkla açan Türkçe kokpit

## Kabul

- Paneller taşınır, boyutlanır, kaydedilir, varsayılana döner; eski yerleşim yeni sürümde bozulmadan açılır (göç testi).
- Dosya ve ajan çıktısı tek tıkla açılır; uzak dosya makine etiketiyle görünür.
- İki makine Bilgisayarlar sekmesinde canlı; bağlantı yoksa son bilinen durum ve zaman.
- Gözle kontrol `kişi:` onayıyla kapanır.

## Boyut gerekçesi

L: iki kütüphanenin gömülmesi, panel yerleşimi ve göç, 12 sekme, Dosya Merkezi (TreeView), çıktı kartları ve veri uçları.

## İç tarama

- Kokpit bugün tek parça: `harita/kokpit.js` 1382, `harita/harita.html` 908, `eklenti/yh-harita/extension.js` 1566 satır; F-0075 4. dalda modüllere bölünür.
- `haritaveri.py` JSON kaynağı; testler `tests/test_eklenti*.py`.
- VS Code TreeView API (platform): Dosya Merkezi için webview'den hafif.
- VAREZ R-104 `katalog.db` `dosya.ajan` sütunu: ajan çıktılarının kaynağı.
- Webview CSP: kütüphaneler yerel dosyadan yüklenir.

## Dış tarama

Yıldız ve tarih ağdan doğrulanmadı (`[arastirma] ag = sor`); `yh fikir dogrula F-0079 --ag izinli` ile denetlenir.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| mathuo/dockview | ? | ? | MIT | TypeScript | 3 | uyarla | bağımlılıksız panel yerleşimi; sürükle, böl, sekme grubu, yerleşim kaydı |
| cytoscape/cytoscape.js | ? | ? | MIT | JavaScript | 3 | uyarla | grafik; bileşik düğüm, zoom, filtre |
| golden-layout/golden-layout | ? | ? | MIT | TypeScript | 1 | reddet | bakım yavaş, sürüm göçü zor |
| caplin/FlexLayout | ? | ? | ISC | TypeScript | 1 | reddet | React gerektirir |
| visjs/vis-network | ? | ? | Apache-2.0 / MIT | JavaScript | 2 | reddet | bileşik düğüm desteği zayıf |
| jacomyal/sigma.js | ? | ? | MIT | TypeScript | 1 | reddet | WebGL büyük grafik; bileşik düğüm yok, graphology ister |

## Sorgular

- `yh sor benzer "kokpit"`, `"panel"`, `"dosya merkezi"`: MOT-HRT (F-0064) kokpit işleri bulundu; yerleşim ve 12 sekme işi yok. MOT-HRT-51 bağımsız kalır.
- Kişi kararı K-0328: dockview ve cytoscape.js gömülür.

## Seçilen yol

dockview ve cytoscape.js sabit sürümle gömülür (uyarla); Dosya Merkezi VS Code TreeView; sekmeler `yh … --json` verisini okur. Sekme içerikleri kokpit kodunda yazılır.

## Neden hazırı değil

Kütüphaneler yerleşimi ve grafiği verir; yh'nin madde, makine, ajan çıktısı ve dosya verisini gösteren sekmeler projeye özgü. React tabanlı çözümler build adımı ister, eklenti build'siz.

## Lisans

dockview MIT, cytoscape.js MIT: kaynak dosyası değiştirilmeden `eklenti/yh-harita/media/vendor/` altına konur; lisans metni yanında, sürüm ve SHA256 `vendor/SURUMLER.md`'de. İndirme kişi onaylı (K-0328), EKO-KPT-1a maddesinde.

## Yapı taslağı

alan: EKO-KPT

- 1 Gömülü kütüphaneler
  - 1a dockview + cytoscape.js | sade: kişi onaylı (K-0328), sabit sürüm, lisans dosyası, SHA256 `vendor/SURUMLER.md`, yerel yükleme (CSP) | dosyalar: eklenti/yh-harita/media/vendor/
- 2 Panel yerleşimi | sonra: 1
  - 2a dockview yerleşimi | sade: sürükle, taşı, boyutlandır, sağ / sol / alt, sekme grubu, bölünmüş görünüm, gizle; workspaceState'te sürümlü kayıt; varsayılana dön | dosyalar: harita/kokpit.js, eklenti/yh-harita/src/panel/
  - 2b Göç testi | sade: eski yerleşim JSON'u yeni sürümde açılır; yeni sekme bozmaz | sonra: 2a | dosyalar: eklenti/yh-harita/src/panel/, tests/test_eklenti_panel.py
- 3 Genel Bakış ve Bilgisayarlar | sonra: 2
  - 3a İki makine canlı | sade: nabızdan durum, aktif proje / görev, ajanlar, CPU / GPU / RAM, Git senkron; bağlantı yoksa son bilinen durum + zaman | dosyalar: harita/kokpit.js
  - 3b Genel Bakış | sade: ilerleme, aktif projeler, biten / bekleyen, engeller, son commit, son olaylar | sonra: 3a | dosyalar: harita/kokpit.js
- 4 Projeler ve Ekosistem Haritası | sonra: 2
  - 4a Proje kartları ve seçici | sade: kart alanları, aç / dosyalar / harita; seçim akışı o projeye yönlendirir | dosyalar: harita/kokpit.js
  - 4b Ekosistem grafiği | sade: cytoscape.js; zoom, kaydır, sürükle, filtre, bileşik düğüm grubu; tık → bağlılar; sorun etkisi | sonra: 4a | dosyalar: harita/kokpit.js
- 5 Dosya Merkezi | sonra: 2
  - 5a TreeView | sade: proje seçici, ağaç, arama, tür filtresi, büyük / son değişen, breadcrumb, tam yol; izinli kökler, traversal reddi | dosyalar: eklenti/yh-harita/src/dosya/
  - 5b Eylemler | sade: VS Code'da aç, konumu göster, yolu kopyala; uzak dosya makine etiketiyle (Remote-SSH ya da `yh uzak` ile getir) | sonra: 5a | dosyalar: eklenti/yh-harita/src/dosya/
- 6 Ajanlar ve çıktı kartları | sonra: 5
  - 6a Çıktı kartı | sade: R-104 katalog.db `dosya.ajan` + koşu kayıtları; [STL aç] [Blender aç] [Rapor aç] [Konum] [Yolu kopyala] | dosyalar: eklenti/yh-harita/src/cikti/
  - 6b Kişi işlem kartı | sade: dosya, klasör, ajan, makine, komut tek tık | sonra: 6a | dosyalar: eklenti/yh-harita/src/cikti/
- 7 Kalan sekmeler | sonra: 2
  - 7a İş Listesi, Git / Ortak Depolar, Bilgi ve Kararlar, Skills / MCP / Hooks, Modeller, Ayarlar | sade: `yh … --json` verisi | dosyalar: harita/kokpit.js
- 8 Veri uçları
  - 8a `yh eko … --json` | sade: proje, makine, grafik, dosya, çıktı, git; tek sürümlü şema; nabza CPU / GPU / RAM eklenir | dosyalar: motor/yolharitasi/haritaveri.py, motor/yolharitasi/cli.py, tests/test_eko_json.py

## Etki

Kişinin günlük ekranı değişir; eski yerleşim göçle korunur. Dağılım: 1–7 laptop (`eklenti/`, `harita/`), 8 masaüstü (`motor/`). Görsel maddeler `kişi:` onayı ister.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-1a|EKO-KPT-1a]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-1|EKO-KPT-1]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-2a|EKO-KPT-2a]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-2b|EKO-KPT-2b]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-2|EKO-KPT-2]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-3a|EKO-KPT-3a]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-3b|EKO-KPT-3b]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-3|EKO-KPT-3]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-4a|EKO-KPT-4a]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-4b|EKO-KPT-4b]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-4|EKO-KPT-4]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-5a|EKO-KPT-5a]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-5b|EKO-KPT-5b]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-5|EKO-KPT-5]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-6a|EKO-KPT-6a]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-6b|EKO-KPT-6b]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-6|EKO-KPT-6]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-7a|EKO-KPT-7a]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-7|EKO-KPT-7]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-8a|EKO-KPT-8a]], [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-8|EKO-KPT-8]]
<!-- /yh:baglar -->
