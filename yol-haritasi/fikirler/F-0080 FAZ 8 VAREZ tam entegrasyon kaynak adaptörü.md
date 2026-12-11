---
tur: fikir
id: F-0080
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
boyut: L
oncelik: hemen
merdiven: 2
dogrulandi: evet
maddeler: eko-vrz-1, eko-vrz-1a, eko-vrz-2, eko-vrz-2a, eko-vrz-3, eko-vrz-3a, eko-vrz-3b, eko-vrz-4, eko-vrz-4a, eko-vrz-5, eko-vrz-5a, eko-vrz-6, eko-vrz-6a
ilerleme: 13/13
uygulandi: 2026-12-11
---
# F-0080 FAZ 8 VAREZ tam entegrasyon: kaynak adaptörü, model kataloğu, yönlendirme, Jarvis

## Amaç

VAREZ arbiter, model kataloğu, görev yönlendirme ve Jarvis yh'ye bağlanır; VAREZ içi işler VAREZ haritasında yürür

## Kabul

- Model kataloğu iki makinede sha256 ile kayıtlı; yinelenen model raporu çıkar; indirmeden önce katalog sorgulanır.
- Görev, kaynağa (VRAM / RAM / GPU / yük) göre desktop, laptop ya da CPU'ya yönlenir; sürekli servis yok.
- Jarvis proje listesini yh'den okur (VAREZ izin ve denetim zinciriyle).
- Bir çapraz proje sorunu etkilenen projelerde doğrulama göreviyle birlikte kapanır (test + commit kanıtı).

## Boyut gerekçesi

L: arbiter adaptörü, iki makinede model tarayıcı ve katalog, kaynak tabanlı yönlendirme, Jarvis köprüsü (VAREZ haritasında), çapraz proje sorun yürütme.

## İç tarama

- VAREZ `varez/resources/arbiter.py`: snapshot, Need, need_for, fits, Lease, may_unload_llm. Yeniden yazılmaz; alt süreçle okunur.
- VAREZ R-092 (model envanteri, kişi kararı bekliyor) ve R-104 (dosya düzeni): katalog bunlarla birleşik olur.
- `yh fikir --motor <ad>` (F-0062): VAREZ içi işler VAREZ haritasına kaynak iziyle yazılır; bu oturumda VAREZ haritasına yazılmadı.
- F-0075 koordinatörü ve grafik modeli: yönlendirme ve sorun yürütme bunların üstüne kurulur.

## Dış tarama

Merdiven 2. basamakta durdu: kaynak yönetimi VAREZ'de var (arbiter), model listesi LM Studio `lms ls` ve klasör taramasıyla alınır. Dış depo gerekmiyor.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer "model"`, `"arbiter"`, `"Jarvis"`, `"VAREZ"`: yh haritasında aynı iş yok; VAREZ haritasındaki R-092 / R-104 kaynak olarak anılır.

## Seçilen yol

Arbiter adaptörle okunur; model kataloğu stdlib (`yol-haritasi/eko/modeller.toml`); VAREZ içi işler `yh fikir --motor varez` ile VAREZ haritasına; yh yalnız köprü ve kayıt tutar.

## Neden hazırı değil

Kaynak yönetimi hazır (VAREZ arbiter) ve kullanılır; eksik olan iki makineli model kataloğu ve yh görevlerini kaynağa göre yönlendiren ince köprü.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-VRZ

- 1 VAREZ haritasına devret
  - 1a Motor fikirleri | sade: VAREZ içi işler `yh fikir --motor varez` ile açılır (kaynak izi); VAREZ deposuna yazma kişi onayı | dosyalar: .yolharitasi.toml
- 2 Kaynak adaptörü | sonra: 1
  - 2a Arbiter okuma | sade: `varez.resources.arbiter` snapshot / need_for / fits alt süreçle okunur, yeniden yazılmaz; yük nabza; `gerek::` eşleşmesi | dosyalar: motor/yolharitasi/eko/kaynak.py, tests/test_eko_kaynak.py
- 3 Model kataloğu | sonra: 1
  - 3a Tarayıcı | sade: LM Studio (`lms ls`), Ollama, C:\AI (ComfyUI, TripoSG) klasörleri; ad, sürüm, sha256 (değişince), boyut, makine, çalıştırıcı; R-092 ile birleşik | dosyalar: motor/yolharitasi/eko/model.py, tests/test_eko_model.py
  - 3b Katalog ve yineleme | sade: `yol-haritasi/eko/modeller.toml`; aynı hash iki yerde → rapor; indirme öncesi sorgu; laptop yerel kopyası serbest | sonra: 3a | dosyalar: motor/yolharitasi/eko/model.py, yol-haritasi/eko/modeller.toml, tests/test_eko_model.py
- 4 Kaynak tabanlı yönlendirme | sonra: 2, 3
  - 4a Dağıtım | sade: VRAM / RAM / CPU / GPU, öncelik, model gereksinimi, kişinin aktif GPU kullanımı, anlık yük → desktop / laptop / CPU; sürekli servis yok | dosyalar: motor/yolharitasi/eko/koordinator.py, tests/test_eko_koord.py
- 5 Jarvis köprüsü | sonra: 1
  - 5a Jarvis → yh | sade: VAREZ haritasında motor fikri; yh tarafı `yh eko proje liste|sec`, `yh sor durum --json` uçlarını sabitler; yalnız VAREZ ToolExecutor izin + denetim zinciriyle | dosyalar: motor/yolharitasi/cli.py
- 6 Çapraz proje sorun yürütme | sonra: 4
  - 6a Tek sorun, bağlı doğrulama | sade: tek sorun kimliği; etkilenen projelerde doğrulama görevi; test + commit kanıtı; birlikte kapanış | dosyalar: motor/yolharitasi/eko/grafik.py, motor/yolharitasi/eko/koordinator.py, tests/test_eko_koord.py

## Etki

VAREZ deposuna yazma her adımda kişi onayı (K-0280). Model indirmeleri yinelenmez. Dağılım: 1, 2, 3b, 4, 6 masaüstü; 3a ve 5 laptop.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-1a|EKO-VRZ-1a]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-1|EKO-VRZ-1]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-2a|EKO-VRZ-2a]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-2|EKO-VRZ-2]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-3a|EKO-VRZ-3a]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-3b|EKO-VRZ-3b]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-3|EKO-VRZ-3]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-4a|EKO-VRZ-4a]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-4|EKO-VRZ-4]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-5a|EKO-VRZ-5a]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-5|EKO-VRZ-5]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-6a|EKO-VRZ-6a]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-6|EKO-VRZ-6]], [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-8|EKO-VRZ-8]]
<!-- /yh:baglar -->
