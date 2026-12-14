# Mutasyon kopyası testleri depodaki motorla koşuyor

- Tarih: 2026-11-27

## Belirti
[soylendi] scratchpad'e kopyalanan motor/ bozuldu, PYTHONPATH ona verildi; bütün mutasyonlar KAÇTI (testler OK)

## Sebep
[soylendi] tests/__init__.py depo kökündeki motor/'u sys.path başına ekliyor; PYTHONPATH yok sayılıyor

## Çözüm
[soylendi] kopyaya motor + tests + sablonlar + skills + docs birlikte alınır, testler kopyanın kökünde (cwd) koşar

## Nasıl yakalanır
[soylendi] ilk turda her mutasyon kaçıyorsa önce yüklenen modülün yolunu doğrula
