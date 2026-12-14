# Gerçek cihaz denemesi 2026-12-15 (Aşama 1-4)

- Tarih: 2026-12-15
- Makine: masaüstü (ana). Dizüstü kopuk, tek cihaz kipi. Kod: main 95a99820.
- Yöntem: hafıza ve iş verisine dokunan her deneme geçici klonda yapıldı (`C:/Projeler/yh-wt/dk1..dk4`, `YH_EV` geçici ev).
  `yh hafiza gecis` çalıştırılmadı. Zamanlanmış görev kurulmadı. Dışarıya mesaj gitmedi.

## Aşama 1
- [tahmin] Tam takım 3.12 ve 3.11: ikisinde de 4687 test geçti (22 platform atlaması), ruff temiz, mypy 3.12 ve 3.11 temiz (kanıt: deneme dalı tam takım çıktıları; tarih: 2026-12-15)
- [tahmin] Gerçek veri karşılaştırması: ROADMAP haritası ve çalışma ağacı denemeden önceki hâliyle aynı. Ev klasöründe yalnız önbellek değişti (kanıt: önce/sonra sha256 listeleri; tarih: 2026-12-15)
- [tahmin] Hata: keşif önbelleği YH_EV'e bakmıyor; testler kişinin ~/.yolharitasi/onbellek klasörüne tmp* klasörleri yazıyor, 12-05'ten beri yüzlerce birikmiş (kanıt: kesif.py kullanici_onbellegi Path.home(); tarih: 2026-12-15)
- [tahmin] yh doktor çalıştı. Tek sorun: OmniRoute kurulu ama port 20128 kapalı. Bu gerçek durum (kanıt: dk klonu doktor çıktısı; tarih: 2026-12-15)
- [tahmin] Maliyet panosu ve günlük bütçe (P27) çalıştı: toplam doğru, bütçe aşınca DUR, günde tek soru, Devam günü açtı (kanıt: sonuc-dk1; tarih: 2026-12-15)
- [tahmin] Yedek (P28) yarım çalıştı: al, geri yükle, SHA256 ve yh dogrula temiz, zipte sır yok. İki hata: sır süzgeci gunluk_token gibi sayı ayarlarını da atıyor; çıktı UTF-8 değil (kanıt: sonuc-dk1; tarih: 2026-12-15)
- [tahmin] Gece yedeği için yedek-gorev.ps1 elle kurulumda bozuk: tırnak, çıkış kodu, BOM, PATH. /RU yoksa yalnız oturum açıkken koşar. Makinede tek disk (C:) var; dış disk ya da ağ hedefi gerekir (kanıt: sonuc-dk1; tarih: 2026-12-15)
- [tahmin] Bitmiş iş kapısı (P20) öntanım `uyari` kipinde testsiz işi uyarıyla kapatıyor. `sert` kip doğru engelliyor. Hata: yerel main yoksa kapı sessizce geçiyor (kanıt: sonuc-dk1; tarih: 2026-12-15)
- [tahmin] CORE keşif raporu masaüstünde `C:\VAREZ-SIRKET-RAPOR\CORE-KESIF.md` yerinde. varez-plan klasörü (02-EKSIKLER, paket dosyaları) bu makinede yok (kanıt: dosya araması; tarih: 2026-12-15)

## Aşama 2-4
- [tahmin] Çalıştı: P03, P05, P06, P08, P10, P11, P12 (gecis hariç), P21, P29, P32, #55 ajan yönlendirme (kanıt: sonuc-dk2, dk3, dk4; tarih: 2026-12-15)
- [tahmin] Yarım: P04 gerçek limit metnini tanımıyor ("You've hit your 5-hour limit"), yedeğe geçiş benzetimle çalıştı (kanıt: sonuc-dk2; tarih: 2026-12-15)
- [tahmin] Yarım: P37 yalıtım TEMP'te çalışıyor. C:\Projeler ve C:\VAREZ-SIRKET altında icacls bütünlük düzeyi "Erişim engellendi" veriyor, işçi başlamıyor, yh yalitim ise tamam diyor (kanıt: sonuc-dk2; tarih: 2026-12-15)
- [tahmin] Yarım: P22 `kos sonraki --baslatma` salt okur değil, haritaya yazıyor (kanıt: sonuc-dk3; tarih: 2026-12-15)
- [tahmin] Hata: P23 geri alınamaz türdeki soruyu vekil otonom yanıtlıyor; belge bunu yasaklıyor (kanıt: sonuc-dk3; tarih: 2026-12-15)
- [tahmin] Hata: P08 klasörü ya da toml'u olmayan kayıtlı proje görev listesinden sessizce düşüyor (kanıt: sonuc-dk4; tarih: 2026-12-15)
- [tahmin] Hata: P09 Windows'ta stdin NUL iken isatty doğru dönüyor; onay ve hafıza onayla EOFError ile çöküyor (kanıt: sonuc-dk4; tarih: 2026-12-15)
- [tahmin] Ölçüm: bu haritada tek `yh ekle` yaklaşık 13 sn; 8 eşzamanlı eklemede 1'i 60 sn sonra "harita kilitli" verdi (kanıt: sonuc-dk4; tarih: 2026-12-15)
- [tahmin] P12 geçişi çalıştırılırsa gerçek hafızada 163 not, 637 satır etkilenir. Kişi onayı bekliyor (kanıt: sonuc-dk4; tarih: 2026-12-15)

## Düzeltme dalları
- [tahmin] Her hata ayrı dalda, testle düzeltildi: yh/fix/yedek-utf8, yh/fix/yedek-sir-suzgeci, yh/fix/yedek-gorev, yh/fix/bitis-kapisi-ana-dal, yh/fix/gorevler-kayip-proje, yh/fix/nul-girdi-isatty, yh/fix/vekil-geri-alinamaz, yh/fix/limit-deseni, yh/fix/baslatma-salt-okur, yh/fix/yalitim-gercek-yer, yh/fix/kesif-onbellek-ev (kanıt: dalların commit'leri; tarih: 2026-12-15)
