---
name: eko-vrz
description: >
  yol-haritasi deposunda «eko-vrz» iş türü (FAZ 8 VAREZ tam entegrasyon) için çalışma rehberi: VAREZ'i ayardan
  bulma, arbiter okuma, model kataloğu, kaynak tabanlı dağıtım, çapraz proje sorun, Jarvis ve orkestrasyon JSON
  uçları, kanıt biçimi. Yalnız paket kodu `EKO-VRZ-` ile başlıyorsa kullan.
---

# eko-vrz: VAREZ entegrasyonu işleri

Amaç (F-0080, F-0090): tek Jarvis işi yh üstünden yürütür; ikinci dağıtıcı, ikinci zamanlayıcı kurulmaz. VAREZ'in
içindeki iş VAREZ haritasında yürür; bu depo yalnız yh tarafını yazar.

## 1. VAREZ sınırı

- VAREZ'in yeri `[[motor]]` kaydından gelir (`ayar.motorlar`); yol, makine adı, port koda yazılmaz (K-0403).
- VAREZ kodu ayrı süreçte okunur: `[eko] kaynak_motor` / `kaynak_modul` ile değiştirilebilir, `-I -B` (depoya
  `__pycache__` bile yazılmaz), zaman aşımı var. Motor VAREZ'i kendi sürecine `import` etmez.
- Kayıt, dosya, modül yoksa ya da okuma bozulursa hata fırlatılmaz: `var=False` + `neden`. Yeni köprü de böyle
  yapılır; VAREZ'siz makinede dağıtım aynen sürer.
- VAREZ tarafında değişiklik gerekiyorsa `yh fikir "…" --motor VAREZ`: o depoya yazar, kişi onayı ister (K-0875).

## 2. Yer bul

| Konu | Kod | Test (`tests/`) |
|---|---|---|
| Arbiter okuma | `motor/yolharitasi/eko/kaynak.py` (`oku`) | `test_eko_kaynak.py` |
| Model kataloğu | `motor/yolharitasi/eko/model.py`, alanlar `motor/yolharitasi/eko/sema.py`, kayıt `yol-haritasi/eko/modeller.toml` | `test_eko_model.py`, `test_eko_sema.py` |
| Dağıtım, geçiş kartı, ortak kapanış | `motor/yolharitasi/eko/koordinator.py` | `test_eko_koord.py` |
| Nabızdaki kaynak alanı | `motor/yolharitasi/ekip_uzak.py` | `test_ekip_uzak.py` |
| Sorunun etkilediği projeler | `motor/yolharitasi/eko/grafik.py` (`sorun_projeleri`) | `test_eko_grafik.py` |
| Komutlar | `motor/yolharitasi/cli.py` | `test_eko_json.py` |

Koordinatöre ya da `ekip_uzak.py`'ye dokunan iş `test_ekip_*.py` ve `test_operasyon.py`'yi de koşar.

## 3. Bu türün tuzakları

- Kütüphane işlevi komut demek değil: `kataloga_yaz`, `dagit`, `dogrulama_verisi`, `sorun_kapat` (koordinatör) yazıldığı
  sırada CLI'ye bağlı değildi. `yh sor durum --json` ve `yh eko yetenek ara` da yoktu. Köprü maddesi (5a, 7a, 7b)
  başlarken `grep` ve `--help` ile bak; olmayan komutu "var" diye yazma.
- JSON ucunu Varez salt okuma aracı olarak çağırır: biçim sabit, sorgu hiçbir şey yazmaz, hata da okunur biçimde
  döner.
- Maddenin `dosyalar::` listesi yetmeyebilir: ortak şema (`sema.py`, K-0887) ve nabzı yazan `ekip_uzak.py` (K-0893)
  sonradan gerekti. Listede olmayan dosya için önce `yh sor`, sonra yaz.
- Katalog model dosyasını okur, taşımaz, silmez; özet önbelleği `.yolharitasi/` altındadır, git'e girmez.

## 4. Kanıt ve kapanış

- Sahte arbiter testi gerçek okuma değildir. Gerçek VAREZ okunduysa `ölçüm: vram_free 9135 MB` gibi sayıyla yaz,
  okunmadıysa "gerçek makinede koşulmadı" de. Uçtan uca sınanmayan halkayı `sınır:` diye belirt.
- Test paket olarak koşulur (`py -3.12 -m unittest tests.test_eko_kaynak tests.test_altsurec_kodlama`): alt süreçli
  testte `text=True` yanına `encoding` şart.
- `yh bitti <KOD> --kanit "dosya: <yol> · test N/N (<test modülleri>) · ruff ve mypy temiz"`.
