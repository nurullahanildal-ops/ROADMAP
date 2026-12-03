# Yarım hat gerçek deneme (YAY-HER-12)

## Deneme 2 — ikinci proje (asıl proje, kopya değil), 2026-12-04

Kişi isteği (2026-12-04): "<ikinci proje>'e bitmiş sürümü kur ve bu yarım projede koş." İlk plan (ilk aday
Agent kopyası, K-0191 / K-0193) bu istekle değişti: deneme kopyada değil, yh'nin zaten kurulu olduğu asıl projede yapıldı.

### Kurulum

- Kullanıcı düzeyi yh kopyası (`~/.claude`) `kur_kullanici.py --guncelle` ile güncellendi (4 eksik, 9 eski dosya). İkinci hesap
  dizini güncellenemedi: komut izin denetimine takıldı.
- Projede `yh init`: yalnız `[baglayicilar] hafiza` satırı ve `docs/yol-haritasi/hafiza/` eklendi.
- `yh uret`: harita güncel motorla yeniden üretildi; `Harita.canvas` silindi (MOT-HRT-23b, bilinçli).
- `yh dogrula`: 0 hata, 223 uyarı (kırık bağlantı, not adı).

### Hat

`yh yarim --hepsi` 7 koşuda 19/20 adıma geldi:

| Adım | Sonuç |
| --- | --- |
| 1-10 | tamam (2 amaç, 4 taban, 8 bulgular onay turuna ertelendi) |
| 11 sorgu bulguları | ilk koşuda takıldı (ajan çıktısı bekliyor); denetçi cevabı yazıldı: 4 bulgu kabul, 0 düştü |
| 12-13 | tamam (onay turuna ertelendi) |
| 14 güvenlik taraması | iki kez takıldı: 8 kritik açık; kapatılınca yeniden taramada S-0023..30 olarak geri açıldı. MOT-BAS-127 düzeltmesinden sonra geçti: 9 açık (yüksek 2, düşük 7), kritik 0 |
| 15-18 | tamam |
| 19 onay turu | 12 konu; kişi (K-0011): "hepsi; 1 düzelt; 10, 11 beklesin". 10 konu uygulandı; ikinci turda 5 yeni sorgu konusu geldi, öneriyle cevaplandı. **Bekliyor:** boşluk (ücretli servisler) ve toplama (151 kalem: 1 dal birleştir, 41 dal arşivle ve sil) |
| 20 kod kapısı | çalışmadı (onay turu açık) |

Güvenlik adımındaki 8 kritik açığın hepsi yanlış alarm: eşleşmeler `tests/`, `tests/fixtures/` ve `<paket>/evaluation/suites/` içindeki
temizleyici sınama verisi (sahte anahtar); `brand/dist/tokens.json` tasarım jetonu dosyası. Kişi kararıyla (K-0010) kapatıldı.
Kalan "parola / anahtar ataması" listesindeki `runtime/gateway/devices.json` git dışı (`.gitignore: runtime/`) ve değer SHA-256 özeti.

Taban (kişi onayıyla bir kez): build geçti, test geçti (`npm --prefix apps/jarvis run test`), tip geçti, lint kırık (134 ruff
hatası, S-0042). Not: taban testi yalnız apps/jarvis npm testi; Python testleri komut listesinde yok.

Kişiye sorulan soru: 3 (güvenlik kapatma, oto commit, onay turu); onay turu iki cevapla 15 konu uyguladı.

### Bulunan hatalar (--bulundu YAY-HER-12a)

- MOT-BAS-124 keşif amaç adayı: ayarda `amac` varken defterden alakasız cümle seçiliyor.
- MOT-BAS-125 kurulum düğümü ilk alana (UI-UX) ve alakasız bağımlılıklarla düşüyor.
- MOT-BAS-126 mimari döngü bulgusunun kanıt satırı yanlış dosya.
- MOT-BAS-127 güvenlik taraması sınama verisini kritik sayıyor; `--hepsi` duruyor.
- MOT-BAS-128 oto commit, projenin `her_zaman_sor` listesinde `commit` varken de çalıştı: 13 yerel commit (push yok, yalnız
  `docs/yol-haritasi/` dosyaları).
- MOT-BAS-129 ağaç alanları kategoriye dağılmıyor, neredeyse hepsi UI-UX'e düşüyor.
- MOT-BAS-130 aynı güvenlik bulgusu iki adımda iki kez sorun açıyor.

MOT-BAS-127 bu oturumda düzeltildi (`backend.py`, `guvenlik.py`, 2 yeni test).

### Durum

Yarım: 19/20. Kalan: onay turunda boşluk ve toplama konuları (kişi bekletti), sonra kod kapısı ve ilk devir kartı.
Asıl projede git durumu değişti (kurulum isteği gereği): yh yerel commit'leri (kişi: "olduğu gibi kalsın") + commit'lenmemiş
yh dosyaları. Push yok.
