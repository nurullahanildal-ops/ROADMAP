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

- MOT-BAS-131 öteki projenin adı depo sahibinin kamu adıyla aynıysa bekçi testi kırılıyordu (deneme yer imine adı yazınca).
- MOT-BAS-132 devir kartının "Yolda" satırı sınırsız: 63 satırlık kartın 51'i "Yolda".

MOT-BAS-127 ve MOT-BAS-131 bu oturumda düzeltildi (commit c11f8b65, 18c5ae66; tam takım 2423 test geçti, 11 atlandı).

### İlk devir kartı (adsızlaştırılmış; 51 "Yolda" satırı çıkarıldı)

```text
SONRAKİ ADIM ─────────────────────────────────────────────────
Proje   <proje> · %47 (214 / 447) · bitiş ~9 hafta (olası 6–14)
Biten   yok (bu oturumda kapanan madde yok)
Sırada  UI-SRC-2 Açık git dalı: <dal> (3 commit önde) · UI / UX › <uygulama>/server/src › 2
        neden: canlıyı bozan iş (P1)
Sohbet  AYNI · bağlam bilinmiyor
Model   Sonnet 5.5 · medium · varsayılan
Senden  14 soru (ilk: UI-R102-4 …); 23 iş elinizi bekliyor (ilk: UI-R102-2 …)
Sorun   10 çözümsüz sorun: S-0001, S-0021, S-0022 (+7) · çözüm üret: yh iste sorun S-0001
Commit  Kişisel bilgi var, commit düğmesi atlar: .yolharitasi.toml ve 42 dosya daha (içerik: terim (satır 52)).
Yaz     /yh sorular
──────────────────────────────────────────────────────────────
```

Kartta görülen iki tutarsızlık daha (madde açılmadı, 12b'de bakılır): "Biten yok" diyor ama hat adımları bu oturumda kapandı;
"Sırada" bir açık dal maddesi (toplama konusu kişide beklerken).

### Durum

Yarım: 19/20. Kalan: onay turunda boşluk ve toplama konuları (kişi bekletti), sonra kod kapısı.
Asıl projede git durumu değişti (kurulum isteği gereği): yh yerel commit'leri (kişi: "olduğu gibi kalsın") + commit'lenmemiş
yh dosyaları. Push yok.

## Deneme 3 — ikinci projenin geçici kopyası, onay turu ve 20/20, 2026-12-04

- Kurulum: `kur_kullanici.py --hesap ~/.claude --guncelle` ile 3 eski dosya yenilendi (`skills/yh/reference/kos.md`, `commands/yh-fikir.md`, `commands/yh-ikinci.md`). İkinci hesap dizini kurulu değil; istenmediği için dokunulmadı.
- Kopya: `backups`, `runtime`, `.venv`, `vendor-src` hariç ~208 MB; önbellek yolu kopyaya çevrildi (gerçek proje önbelleğine yazılmasın).
- `yh yarim --hepsi`: 19/20, onay turunda durdu (UI-R102-32s, 2 konu: boşluk, toplama).
- `yh cevap UI-R102-32s "hepsi"` → K-0027..K-0029: 2 konu uygulandı, 151 onay, 0 ret.
- `yh yarim --hepsi` yeniden: **20/20**; 19. onay turu tamam, 20. kod kapısı tamam ("hat kurulu değil" uyarısı, kapıya kalan iş yok).
- İlk devir kartı: proje %47 (215 / 448), sırada UI-SRC-2; 13 soru, 23 iş kişide; 10 çözümsüz sorun.
- Asıl proje: `git status` 44 dosya, HEAD b73929e; denemeden önce ve sonra aynı.
- Takılan adım: yok. Toplama kopyada uygulandı: dal 42 → 2, 82 yedek etiketi (gerçek projede 42 dal, 0 etiket; dokunulmadı). Gerçek projede aynı toplama kişi onayıyla ayrıca yapılır.

## Deneme kaydı (YAY-HER-12b), 2026-12-09

### Kişiye sorulan soru

Sayım kaynağı: bu deponun olay günlüğü (`_durum/olaylar.jsonl`, izlenmeden önceki son hali `git show 7f99ba38^:…`, 4534 satır,
2026-12-01'den başlar). `yay-her-12` ağacına bağlı olaylar: `sorun` 2, `karar` 2, `cevap` 1, `kapi_onay` 1, `bitti_reddi` 2.

- Günlükte görünen kişi soruları: 2 sorun (S-0072 engel, S-0074 onay), 2 karar (K-0235, K-0276).
- `sorunlar/` klasöründe denemeye bağlı soru kaydı 4: S-0050, S-0051, S-0072, S-0074. S-0050 ve S-0051 günlük penceresinden
  (2026-12-01) önce açıldığı için olay sayımına girmiyor.
- İkinci projenin içinde sorulan sorular (deneme 2'de elle yazılan 3) o projenin kendi günlüğünde; günlük bu makinede (dizüstü) yok,
  sayılamadı. Sayım YAY-HER-12c olarak masaüstüne bırakıldı.

### Takılan adımlar

| Deneme | Adım | Takılma | Çözüm |
| --- | --- | --- | --- |
| 2 | 11 sorgu bulguları | ajan çıktısı bekledi | denetçi cevabı yazıldı |
| 2 | 14 güvenlik taraması | iki kez: sınama verisindeki sahte anahtar kritik sayıldı | MOT-BAS-127 (S-0072) |
| 2 | 19 onay turu | kişi iki konuyu bekletti (boşluk, toplama) | deneme 3'te kopyada "hepsi" |
| 2 | 20 kod kapısı | onay turu açık olduğu için çalışmadı | deneme 3'te geçti |
| 3 | — | yok, 20/20 | — |
| kapanış | YAY-HER-12a `yh bitti` | 2 ret (öteki depo commit'i bulunamadı; kanıt biçimi tanınmadı) | `dosya:` kanıtı |

### İlk devir kartı

Deneme 2 bölümündeki kart (adsızlaştırılmış). Deneme 3 kartı: proje %47 (215 / 448), sırada UI-SRC-2, 13 soru, 23 iş kişide, 10 çözümsüz sorun.

### Bulunan hatalar (her biri `bulundu:: yay-her-12` ağacında)

- Deneme 1 (YAY-HER-12): MOT-BAS-66, 67, 68, 69, 70 — hepsi kapandı.
- Deneme 2-3 (YAY-HER-12a): MOT-BAS-124, 125, 126, 127, 128, 129, 130, 131, 132 — hepsi kapandı.
- Bu kayıtta açılan (YAY-HER-12): MOT-BEY-20 (kart "Biten yok" diyor), MOT-BEY-21 (kart onay beklerken açık dal öneriyor),
  YAY-HER-12c (ikinci projenin günlüğünden soru sayımı).

### İkinci projenin günlüğünden soru sayımı (YAY-HER-12c), 2026-12-09

Kaynak: ikinci projenin `docs/yol-haritasi/_durum/olaylar.jsonl` (masaüstü, 872 satır; 2026-11-26: 463, 2026-12-04: 409).
Aşağıdaki sayılar yalnız 2026-12-04 kayıtlarından (deneme 2-3 günü).

- `soru` olayı (ajanın kişiye sorması gereken an): 13. Dökümü: onay turuna ertelendi 8, her zaman sorulur (gizli) 3,
  her zaman sorulur (push) 1, kapsam dışı 1.
- `cevap` olayı (kişi cevabı yazıldı): 3. Deneme 2'de elle yazılan sayı (3) ile aynı.
- `karar` olayı: 20; kaynağı kişi 17 (proje kapsamı 10, madde kapsamı 7), kod 3.
- `onay_turu`: 3 açıldı, 2 cevaplandı (`onay_turu_cevap`); ilk turda 10 konu uygulandı, 2 kaldı.
- `sorun` olayı: 47 (güvenlik 25, engel 18, borç 4); bunların kişiye soru sayılanı yok, çözümsüz olanlar devir kartında "Senden" satırına düştü.

Sonuç: denemede kişiye fiilen sorulan soru 3 (cevap olayı), kişi kararı 17; 13 soru anının 8'i onay turuna toplanarak
kişiyi tek tek bölmedi. Deneme 2 raporundaki "3 soru" sayısı günlükle doğrulandı.
