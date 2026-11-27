---
tur: plan
dugum: mot-ag-1
tarih: 2026-11-27
---
# MOT-AG-1 Sinir ağı: bir iş bitince bütün notlar ve durum dosyaları senkron, notlar çift yönlü bağlı (F-0010)

- Madde: [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-1|MOT-AG-1]]
- Fikir: [[F-0010 Sinir ağı komutlar arası senkron ve notlar arası çift yönlü bağ|F-0010]]
- Kabul: F-0010 "Kabul" bölümü (7 madde, her biri testli).

## Uygulama planı

Sıra: 1a → 1e → 1b → 1c → 1d → 1f → 1g. 1a omurga; ötekiler onun tüketicisi olarak bağlanır.

1. **1a Yayılım (`motor/yolharitasi/ag.py`).**
   - `BAGLAR: dict[str, tuple[str, ...]]`: olay türü (ya da önek `kos_*`, `yarim_*`) → tüketici adları. Tüketiciler: `gorunum`
     (SIMDI, Roadmap, Bitiş, Canvas, tanıtım), `yerimi`, `kos_durum`, `geri_bag`, `zincir`.
   - `yay(ayar) -> list[str]`: `_durum/ag_imlec.json`'daki son olay sırasından bu yana olayları okur, gereken tüketicileri
     birleştirip her birini bir kez çalıştırır, imleci ilerletir. Tüketici `YhHata` / `OSError` verirse stderr uyarısı, komut düşmez.
   - `cli.calistir`: `DEGISTIREN` kümesi ve `yerimi.guncelle` çağrıları kalkar; yerine her komuttan sonra `ag.yay` (salt okuma
     kipleri olay yazmadığı için kendiliğinden boş geçer; MOT-CEK-6 salt okuma kuralı korunur).
   - `[gorunum] otomatik = false` ayarı `gorunum` tüketicisini kapatmaya devam eder.
2. **1e Bayat durum.** `kos.son_cikis` nedeninde geçen madde / sorun kimliğini çözer; madde `[x]` ya da sorun `kapali` ise
   "(çözüldü)" ekler. Devir kartı ve SIMDI aynı yardımcıyı kullanır (`ag.guncel_mi`).
3. **1b Wikilink alanlar.** Yazıcılar (`islem.sorun`, `suzgec`/`bilgi.karar`, `islem.ekle --bulundu`) değeri
   `[[S-0020 başlık|S-0020]]` / `[[Çekirdek — motorun çekirdeği#^mot-cek-2|MOT-CEK-2]]` yazar. Ayrıştırıcı `[[…|KİMLİK]]` ve `[[…#^id]]` biçimini düz
   kimliğe indirger (tek yardımcı `bicim.kimlik_coz`). `yh yeniden bagla [--uygula]`: eski düz değerleri dönüştürür; kuru koşu
   sayı verir; kimlik sayısı öncesi = sonrası.
4. **1c Geri bağ bloğu.** `geri_bag` tüketicisi değişen düğümlerin sorun / karar / ders / fikir notlarına
   `<!-- yh:baglar -->` … `<!-- /yh:baglar -->` bloğunu yazar (madde, ilgili karar, sorun, ders, fikir). Blok dışına dokunmaz;
   içerik aynıysa yazmaz (gereksiz git farkı yok). Ders bağı `katman.ders_baglari`'ndan.
5. **1d Kapanış zinciri.** `zincir` tüketicisi `bitti` olayında: fikir kartı `maddeler:` hepsi bitti → `durum: tamam`;
   kilometre ilerlemesi; karar notu `uygulandi: <tarih> <ID>`; `bulundu::` kaynağı olan maddeye olay. `islem.cevap`: aynı
   soru metni (benzerlik ≥ 0.9) başka açık maddede de varsa cevap oraya da bağlanır, karar tek kalır.
6. **1f Denetim.** `dogrula`: kopuk bağ (hedef yok) hata, tek yönlü bağ ve yetim not uyarı. `yh ag durum`: düğüm, bağ, yetim,
   kopuk sayısı ≤ 1 KB.
7. **1g Uçtan uca.** `tests/test_ag_uctan_uca.py`: örnek kasada ekle → sorun → cevap → bitti; SIMDI, Roadmap, sorun ve karar notu
   geri bağı, fikir durumu, kos durum güncel; dogrula temiz. Bu kasada `yh yeniden bagla` kuru koşu sonucu kişiye.
8. Belge: TASARIM §23.2 tablosu koddaki `BAGLAR`'a işaret eder; yeni §28 "Sinir ağı". `skills/yh/reference/` altına kısa not.

Her adım sonunda: `py -3.12 -m unittest discover -s tests -t .`, `uvx ruff check .`, `uvx mypy motor`; LF denetimi.

## Riskler

- **Her komutta yavaşlama:** geri bağ bütün notları gezmemeli; yalnız imleçten sonraki olayların düğümleri yenilenir.
- **Kişinin notu:** sorun / karar / ders / fikir notları yh'nin kendi notları; yine de yalnız işaretli blok yazılır (CLAUDE.md
  "kişinin Obsidian notlarının gövdesine kod dokunmaz").
- **Eski biçim:** dönüştürme kuru koşu + kimlik sayısı denetimiyle; geri dönüş `git checkout` ile mümkün, commit kişiye sorulur.
- **Kilit:** `ag.yay` görünüm kilidini (`olay.Kilit`) iç içe almamalı; tüketiciler sırayla, tek kilit altında.
- **Paralel kos:** iki süreç aynı imleci ilerletirse olay kaçmamalı; imleç olay sayısı değil son olay zamanı + satır karması.
