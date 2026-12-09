---
tur: fikir
id: F-0087
durum: arastiriliyor
kaynak: kisi
tarih: 2026-12-09
boyut: L
---
# F-0087 Disk toplama ve silme güvencesi: bütün projeler tek düzende, Claude kalıntıları tek klasörde

## Amaç

Masaüstünde gerçek envanter (FAZ 0 raporu laptop'tan çıkmış, 2 proje görmüş); proje sınıflaması (aktif, yarım, dondur, arşiv, silme adayı); 'silersem ne bozulur' etki sorgusu; silme yerine manifestli karantina; Claude kalıntıları (ekran görüntüsü, ara dosya) tek klasöre; yeni projenin yeri baştan belli.

## Kabul

- Masaüstü gerçek envanteri: C:\Projeler ve öteki kökler (ayardan) bütün projeleriyle.
- Proje sınıflaması (aktif, yarım, dondur, arşiv, silme adayı) kişi tek turda onaylar.
- `yh eko etki-yol <yol>` bir yola kimin bağlı olduğunu listeler.
- Silme yerine manifestli karantina, geri alma komutu.
- Claude kalıntıları tek klasörde, manifestli.
- Yeni proje kökü ayardan önerilir ve kayda girer.

## Boyut gerekçesi

L: envanter yenileme, sınıflama, etki tarayıcısı (çok kaynak), karantina, kalıntı tarayıcısı, yeni proje yeri.

## İç tarama

- FAZ 0 raporu `rapor/c-diski-envanteri.md` yalnız 2 proje görmüş (laptop'tan çıkmış); masaüstünde C:\Projeler altında ~22 klasör, ayrıca C:\FiveM-Dev, C:\AI, C:\projects, Documents\3D-PROJELER.
- `yh eko tara` (EKO-KSF) metadata tarayıcısı var; FAZ 6 manifest motoru (1a–1c) ve mutlak yol etkisi (3a) planlı.
- R-104 düzeni C:\VAREZ (30-arsiv, 80-gecici, 90-cop) var; `toplama_*` modülleri proje içi dağınık iş için.

## Dış tarama

Merdiven 2. basamakta durdu: stdlib (os.scandir, hashlib, subprocess ile schtasks / sc) ve var olan tarayıcı yetiyor.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer "çalışma merkezi"`: EKO-DSK-2, K-0327.

## Seçilen yol

Önce gerçek envanter ve etki sorgusu (silme korkusunu kanıtla gider), sonra karantina ve kalıntı toplama; taşıma dalgaları bunların üstünden.

## Neden hazırı değil

Etki kaynakları (Claude hafızası, kancalar, görevler) yh'ye ve kişinin makinesine özgü; hazır araç yok.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-DSK

- 6 Gerçek envanter
  - 6a Masaüstü envanteri yeniden | sade: `yh eko tara` masaüstünde, kökler ayardan (C:\Projeler, C:\FiveM-Dev, C:\AI, C:\projects, Documents\3D-PROJELER); FAZ 0 raporu düzeltilir | dosyalar: yol-haritasi/rapor/
  - 6b Proje sınıflaması | sade: aktif, yarım, dondur, arşiv, silme adayı önerisi (son commit, son değişim, boyut, kayıt); kişi tek turda onaylar; kayda durum | sonra: 6a | dosyalar: motor/yolharitasi/eko/katalog.py, yol-haritasi/rapor/
- 7 Silme güvencesi
  - 7a Yol etkisi sorgusu | sade: `yh eko etki-yol <yol>`: ~/.claude kancaları ve hafıza, Görev Zamanlayıcı, PATH ve ortam, VS Code çalışma alanları, servisler, junction hedefleri, öteki projelerde mutlak yol (metin dosyası, boyut sınırlı) | dosyalar: motor/yolharitasi/eko/etki.py, tests/test_eko_etki.py
  - 7b Karantina | sade: silme adayı manifestle C:\VAREZ\90-cop\<tarih>\'e taşınır, geri alma komutu; kesin silme ayrı kişi onayı | sonra: 7a | dosyalar: motor/yolharitasi/eko/tasima.py, tests/test_eko_tasima.py
- 8 Claude kalıntıları
  - 8a Kalıntı taraması | sade: proje köklerinde ve ~/.claude altında ekran görüntüsü, ara png/jpg/log, tmp; üreten araç ve bağımlılık (7a) | dosyalar: motor/yolharitasi/eko/kalinti.py, tests/test_eko_kalinti.py
  - 8b Tek klasöre toplama | sade: C:\VAREZ\80-gecici\claude-kalinti\<proje>\ manifestli; üreten araca kalıcı çıktı yolu önerisi | sonra: 8a | dosyalar: yol-haritasi/rapor/
- 9 Yeni proje yeri
  - 9a Kök önerisi | sade: yeni proje kökü `[eko] projeler_koku`'ndan, kayda otomatik | dosyalar: motor/yolharitasi/proje.py, tests/test_proje.py

## Etki

Silme korkusu etki sorgusu + karantinayla kalkar; taşıma dalgaları (3a–3e, 4a) bunların üstünden yürür. Bağ: 3a ← 6a, 7a; 3b ← 6b; 4a karantina (7b) üstünden; 7b ← 1b.
