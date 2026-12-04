# Çok proje uçtan uca deneme (MOT-PRJ-6a)

Tarih: 2026-12-04. Onay: K-0286. Kaynak: F-0062.

## Kurulum

İki yeni, boş proje geçici klasörde (gerçek depolara dokunulmadı): `surucu` (sürücü) ve `modelci` (motor). İkisinde
`git init` + `yh init --sablon yazilim`. Modelci'de `yh alan` + iki madde; biri bitti, biri yarım bırakıldı. Sürücü
ayarına iki `[[motor]]`: `Modelci` (kök `../modelci`, takma `model`) ve kökü olmayan `Kayıp`.

## Adımlar ve sonuç

| Adım | Komut (sürücüde) | Sonuç |
| --- | --- | --- |
| Liste | `yh proje liste` / `--json` | tamam: Modelci %50 (1 / 2), imleç, yarım; Kayıp «klasör yok» |
| Hedef bulma | `yh proje coz "modelciye kesit fikri yaz"` | tamam: Modelci, çıkış 0 |
| Takma ad | `yh proje coz "model projesine"` | tamam: Modelci |
| Kurulu değil | `yh proje coz "Kayıp projesine yaz"` | tamam: kurulu-degil + kök düzelt önerisi, çıkış 1 |
| Bilinmeyen | `yh proje coz "hiçbir şey"` | tamam: seçenek listesi, çıkış 1 |
| Fikir aç | `yh fikir "Kesitten ölçü raporu" --motor model` | tamam: kart motorda (F-0001, `geldigi: Surucu`); sürücüde kart yok |
| Kaynak izi | sürücü `olaylar.jsonl` | tamam: `motor_fikir` (motor, fikir, başlık) |
| Kurulu olmayana | `yh fikir … --motor Kayıp` | tamam: yazmaz, çıkış 1 |
| Devir kartı | `yh devir` | tamam: «Motorlara açılan Modelci F-0001» |
| Harita | `yh uret` | tamam: Roadmap'te `yh:motorlar` bloğu, `harita.json` motorlar alanı |
| Panel | eklenti `projeOzet` + `kenarProjeler` gerçek JSON ile | tamam: «Bağlı projeler · Modelci %50 · Kayıp klasör yok» |
| Salt okunur | liste, coz, uret, devir öncesi / sonrası motor dosyaları özeti | aynı (sha1 değişmedi) |

## Bulgular

1. **Varsayılan harita klasörü kişisel bilgi sayılıyor (MOT-PRJ-9).** Bu makinede yh deposu yer imlerinde olduğu için
   `yol-haritasi` öteki proje adı sayılıyor; yeni projede `.yolharitasi.toml` ve 11 harita dosyası «kişisel bilgi var,
   commit düğmesi atlar» diye işaretlendi. Her bağlı projede yanlış alarm.
2. **Oto commit hatası gerçek nedeni gizliyor (MOT-PRJ-11).** Boş depoda `yh bitti` commit atamadı (gerçek neden: git
   kimliği yok, `Author identity unknown`), ama kayda giden 300 karakter satır sonu uyarılarıyla doldu; neden görünmedi.
3. **Ünsüz yumuşaması (MOT-PRJ-10).** «Kayıp'a yaz» bulunuyor, «kayıba yaz» / «kayıbın» bulunmuyor.
4. Küçük: kök `surucu\..\modelci` biçiminde, çözülmeden gösteriliyor. `yh alan --kategori` kategori adını değil yalnız
   kodu (BE) kabul ediyor. Roadmap motor bloğu yalnız sürücüde `uret` koşunca tazelenir (tasarım gereği, salt okunur).

## Yapılmayan

- Motorda geliştirme (`yh --kok <motor>` ile koşu, MOT-PRJ-5a) ve panelde «O projede aç / Koş» (MOT-PRJ-4b) henüz yok;
  denenmedi.
- Eklenti gerçek VS Code içinde açılmadı; panel işlevleri node ile gerçek çıktıya karşı koşuldu.
