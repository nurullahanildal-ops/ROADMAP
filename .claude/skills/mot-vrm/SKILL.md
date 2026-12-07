---
name: mot-vrm
description: >
  yol-haritasi deposunda «mot-vrm» iş türü (MOT-VRM-NN kodlu maddeler, "Verim ve güvence") için çalışma rehberi:
  token / bağlam ölçümü, bağlam penceresi ve ara kayıt, sağlayıcı (Claude adaptörü) sınırı, tam takım süresi ve
  kırıkları, test izolasyonu, CI, olay günlüğü arşivi, bekleyen soru yaşı, kanıt bekleyen üst madde. Paket
  `MOT-VRM-` ile başlıyorsa ya da bu konulardan birinde ölçüm, verim, test güvenliği işi yapılıyorsa kullan.
---

# mot-vrm: verim ve güvence işleri

Amaç: ölçüme dayanan, davranışı bozmayan, testi ağacı kirletmeyen iş. Kaynak: alan notu
`yol-haritasi/alanlar/Motor/` altında "Verim ve güvence …" (cat edilmez, `yh goster <KOD>`); kararlar K-0174 ve sonrası.

## 1. Yer bul

Büyük dosya (`kos.py`, `kanca.py`, `cli.py`) bütün okunmaz: `grep -n "^def "` ya da konu adıyla ara, en çok 60 satır.

| Konu | Kod (`motor/yolharitasi/`) | Test (`tests/`) |
|---|---|---|
| Madde ölçümü, kademe özeti, paket isabeti | `kos.py`, `olcum.py`, `saglayici.py` | `test_kos_olcum*.py`, `test_kos_isabet.py`, `test_olcum.py` |
| Bağlam penceresi, devir tazeliği | `devir.py` (`pencere`, `tazelik`) | `test_baglam_pencere.py`, `test_devir_tazelik.py` |
| Kancalar, PreCompact ara kaydı | `kanca.py` | `test_kanca*.py` |
| Claude'a özgü her şey (ayar dizini, kullanım, oturum başlatma) | `saglayici.py` | `test_saglayici.py` |
| Model / efor kademeleri | `ayar.py` (`kademe_oku`) | `grep -l kademe tests/*.py` |
| Tam takım (`tam_takim_*`) | `kos.py`, `tam_takim_agac.py` | `test_kos_tam_takim.py`, `test_tam_takim*.py` |
| Olay günlüğü ve arşiv | `olay.py` | `test_olay*.py` |
| Ders kapsamı, proje veri kimliği | `kalip.py`, `katman.py`, `dosya.py` | `test_ders_kapsam.py`, `test_dosya_kimlik.py` |
| Bekleyen soru yaşı | `soruyas.py` | `test_soru_yas.py`, `test_soru_hatirlat_20b.py` |
| Kanıt bekleyen üst madde | `islem.py`, `harita.py` | `test_islem.py` |
| CI | `.github/workflows/ci.yml` | yerelde aynı üç komut |

## 2. Konu kuralları

- **Ölçüm:** bilinmeyen değer uydurulmaz (pencere bilinmiyorsa yüzde yok, R-05). Eski olay kayıtları okunur kalır
  (yeni alan yoksa ayrı grup). "Hızlandı" demek için önce / sonra sayısı kanıta yazılır; benchmark koşusu kişi onaylı.
- **Sağlayıcı sınırı (K-0174):** `claude` komutu, `~/.claude` yolu, stream-json ayrıştırma yalnız `saglayici.py`'de.
- **Kademeler (K-0175):** model / efor ayardan okunur; ayar yoksa davranış aynı.
- **Biçim değişikliği** (olay günlüğü, `limit.json`, ölçüm kaydı): geriye uyumlu; eski dosyayla test.
- **Bölme / taşıma:** davranış aynı kalır; mevcut test değiştirilmeden geçmeli.
- **Kanca:** hata oturumu düşürmez; model çağrısı ve ağ yok.

## 3. Test güvenliği

- Test depoya yazmaz: geçici kök kur, ekran görüntüsü ve çıktı geçici dizine (R-10). Sonra `git status --short`
  testten önceki hâlle aynı olmalı.
- Tarayıcı, gerçek ev dizini, kurulu dış araçlar ve ağ sahtelenir; koşucuda araç kurulu varsayılmaz (MOT-VRM-21b).
- Windows geçici yolu kısa adla (`RUNNER~1`) gelebilir: yolları karşılaştırmadan önce `resolve()` (MOT-VRM-21a).
- Miras alınan test sınıfına test ekleme; alt sınıf aç, miras testleri `None` yap.
- Yeni test dosyası adı `tests/test_<konu>_<NN>.py`.

## 4. "Tam takım kırık" geldiğinde

Önce ağaçta, sonra `yh kos onceki-test` ile HEAD kopyasında koş. Ağaçta geçip HEAD'de düşüyorsa kod yazma:
test ile kodu aynı commit'e girmemiştir; kanıtla kapat, commit dışı dosyaları `bayrak: bulgu` ile bildir.
`git stash`, `checkout --`, `restore` yasak (K-0141).

## 5. Kod ve kapanış

- Yalnız standart kitaplık, 3.11+. Kaynak Edit aracıyla; satır sonu LF
  (`py -3 -c "import sys;print(open(sys.argv[1],'rb').read().count(b'\r'))" <yol>` 0 vermeli).
- Dokunacağın dosyada `git diff --stat <yol>` boş değilse başkasının işi olabilir: silme; çakışıyorsa
  `durum: kapanmadı` + neden.
- Yeni / dokunulan kodda C901 ve BLE001 yaratma (ayrıntı `pyproject.toml` açıklaması).
- Paketteki testler + `grep -l <modül> tests/*.py`, `uvx ruff check .`, `uvx --python 3.12 mypy motor`.
  Tam takımı işçi koşmaz.
- `yh bitti <KOD> --kanit "test N/N tests/… · dosya: motor/yolharitasi/… · ruff/mypy temiz"`; N gerçek çıktıdan,
  `dosya:` yolu boşluksuz, commit'lenmemiş işe SHA yazılmaz.
