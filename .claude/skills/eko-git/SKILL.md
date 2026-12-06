---
name: eko-git
description: >
  yol-haritasi deposunda «eko-git» iş türü (EKO-GIT-NN kodlu maddeler) için çalışma rehberi: Masaüstünde LAN'a özel
  Gitea, sağlayıcı adaptörü (saglayici.py), GitHub push aynası, laptop katılım paketi. Paket `EKO-GIT-` ile başlıyorsa
  ya da araclar/gitea/, motor/yolharitasi/saglayici.py, motor/yolharitasi/eko/, motor/yolharitasi/ekip*.py,
  tests/test_gitea*.py, test_eko*.py, test_saglayici.py dosyalarına dokunuluyorsa kullan.
---

# eko-git: LAN Git altyapısı işleri

Amaç: Gitea / sağlayıcı / ekip / katılım işini ilk denemede kapatmak, PowerShell betiklerini bozuk bırakmamak.
Tasarım `docs/TASARIM.md` §32 "Git" bölümü (tamamı değil: `grep -n "^## 32\.\|^### 32\." docs/TASARIM.md`, 60 satır
`sed -n`). Kos sözleşmesi `skills/yh/reference/kos.md`.

## 1. Yer bul

Büyük dosya bütün okunmaz: `grep -n "^def \|^class "` ile işlevi bul, en çok 60 satır `sed -n`.

| Konu | Kod | Test |
|---|---|---|
| Makine kimliği (`makine_rolu`, `EKIP_ANAHTAR`, `ROLLER`) | `motor/yolharitasi/ekip.py` | `test_ekip_sahip.py` |
| Sağlayıcı arayüzü (`Saglayici`, `git_calistir`) | `motor/yolharitasi/saglayici.py` | `test_saglayici.py` |
| Gitea kurulum betiği (`-Kur`, kuru mod varsayılan, SHA256) | `araclar/gitea/kur.ps1` | `test_gitea_kur.py` |
| Güvenlik duvarı betiği (dar kapsam TCP 3000/2222, `-Kaldir`) | `araclar/gitea/guvenlik-duvari.ps1` | `test_gitea_duvar.py` |
| Git sağlık denetimi (`git_saglik`, `SaglikSonucu`) | `motor/yolharitasi/eko/saglik.py` | `test_eko_saglik.py` |
| CLI: `yh eko saglik git` | `motor/yolharitasi/cli.py` (`a.komut == "eko"`) | `test_eko_saglik.py` |
| Ekip kipi: makine uygunluğu, sahiplik | `motor/yolharitasi/ekip.py`, `ekip_kos.py` | `test_ekip_kos.py` |
| Laptop katılım denetimi | `kur_kullanici.py`, `motor/yolharitasi/ortam.py` | `test_kur*.py` |
| Katılım devir kartı şablonu (henüz yok; açan madde yazar) | `motor/yolharitasi/eko/katilim.py` | `test_eko_katilim.py` |
| TASARIM §32 Git belgeleri (hesap, SSH, ayna, geçiş) | `docs/TASARIM.md` | `tests/test_tasarim_git.py` varsa |

## 2. Değişmez kurallar

- **Kuru mod varsayılan.** PowerShell betikleri (`kur.ps1`, `guvenlik-duvari.ps1`) parametre verilmeden yalnız
  simüle eder; gerçek kurulum `-Kur` ile ve onaylı. Testte gerçek servis / güvenlik duvarı çağrılmaz.
- **Dar kapsam güvenlik duvarı.** Yeni kural eklenirse kaynak adresi `10.77.0.2` + yerel/loopback ile sınırlı
  kalır; geniş `Any` kaynak yasak.
- **Force push ve mirror yasak.** `--mirror`, `--force`, uzak dal silme `git push`'ta yok; test varsa `assert`le.
- **Saglayici arayüzünden geç.** Yeni Git çağrısı doğrudan `subprocess` değil; sağlayıcı adaptörü hazırsa
  `saglayici.git_calistir`'ı kullan; hazır değilse dokunacağın işlev için adaptör maddesini `dependsOn`'a ekle.
- **SHA256 sabit.** `kur.ps1`'de Gitea SHA'sı değiştirilmeden düzenleme yapılıyorsa eski değer korunur; yeni
  sürüm getirilmez (ağ yasak).
- **PS sözdizimi.** PowerShell 5.1 uyumlu: `&&` değil `;`, `/c/...` değil `C:\...`, `mkdir -p` değil
  `New-Item -ItemType Directory -Force`.

## 3. Madde türüne göre yol

- **Betik işi (`araclar/gitea/`):** değişiklik öncesi `git diff --stat araclar/gitea/` ile başka oturumun
  commit'siz değişikliği var mı bak (K-0141). Kuru modun çıktısını test eden `Pester` yok; Python `test_gitea_*.py`
  betik metnini `ParseFile` ile ayrıştırır — sözdizimi hatası oradan görünür.
- **Motor işi (`saglayici.py`, `ekip.py` vb.):** yeni işlevle birlikte CLI bağlantısını da düşün; CLI'siz
  kapanırsa kanıta "CLI yok" yaz, iş aç.
- **TASARIM §32 belgesi:** `grep -n "^## 32\.\|^### " docs/TASARIM.md` ile bölümü bul; bütün dosyayı okuma.
  Yalnız §32 Git bölümüne yaz; önceki alt başlıkların yerini değiştirme. Test: `grep -n` ile varlık denetimi
  yeterlidir — TASARIM dosyasına Python testi yoksa `grep -c "beklenen cümle parçası" docs/TASARIM.md` = 1.
- **Ekip kipi işi:** `BILINEN_ALANLAR` değişirse `test_ekip_sahip.py` ve `test_ekip_kos.py` birlikte güncellenir.
  Makine bilgisi `makine:: üstten miras alınır` kuralıyla maddelere taşınır; elle her maddeye yazılmaz.
- **Katılım işi (`eko/katilim.py`, `kur_kullanici.py`):** gerçek laptop kurulumu kişinin işidir; kanıta
  "kişi kuracak" yaz, `kisi:: el` taşıyan madde kişi onayı olmadan kapatılmaz.

## 4. Kod yazarken

- Kaynak değişikliği Edit aracıyla; yeni dosyadan önce `git ls-files <yol>`.
- Write aracı CRLF yazabilir: `grep -c $'\r' <yol>` 0 olmalı (depo LF).
- **Dokunacağın dosyada başka oturumun commit'siz değişikliği olabilir** (`git diff --stat <yol>`): silme, geri
  alma, stash'leme (K-0141). Kendi işinle karışıyorsa `yh sor --kisiye` ile dur.
- Yalnız standart kitaplık, Python 3.11+.

## 5. Test

- Paketteki `test` satırı + dokunduğun modülün testleri (`grep -l <modül> tests/`), sonra `uvx ruff check .` ve
  `uvx --python 3.12 mypy motor`. Tam takımı işçi koşmaz: sürücü birkaç işte bir ayrı kopyada koşar.
- Senin dokunmadığın test düşüyorsa: `yh kos onceki-test`; önceden varsa kanıta yalnız kendi testini yaz.
- Betik testleri (`test_gitea_*.py`) gerçek PS betiği `subprocess`'e vermez; `ParseFile` ile metin denetimi yapar.
- `test_eko_saglik.py` gerçek `git` / HTTP / SSH çağrısı yapmaz; sahte `subprocess.run` kullanır.

## 6. Kapanış

`yh bitti <KOD> --kanit "test N/N tests/test_gitea_kur.py · dosya: araclar/gitea · ruff/mypy temiz"`.

- `test N/N` gerçek çıktıdaki sayı; eşit değilse yazma.
- `dosya:` yolu depo-göreli, boşluksuz; boşluklu not için üst klasörü ver.
- Yapılmayan parça (gerçek kurulum, gerçek SSH) kanıtta "kişi kuracak / kişi uygulayacak" diye yazılır.
- Commit'lenmemiş iş için SHA yazma; commit sürücünün işi.

## 7. Soru / engel

- Kişiye soru: `yh sor --kisiye "<soru>" --dugum <KOD> --secenek "<gerçek A>" --secenek "<gerçek B>" --oneri "<A>"`.
- Ders çıktıysa `yh ders ekle` (BEYİN'e yazılmaz).
