# Dalga 3: ROADMAP → 00-YOL-HARITASI\ROADMAP (EKO-DSK-3d), kuru deneme

Tarih: 2026-12-10. Onay: kişi K-0841. **Taşıma yapılmadı.** Sürücü bu klasörden çalışıyor; taşıma koşu durmuşken, ayrı
oturumda, kişiyle yapılır. Araç: `eko/tasima.cikar` (yalnız okur).

Kaynak `C:\Projeler\yol-haritasi`, hedef `C:\VAREZ-SIRKET\00-YOL-HARITASI\ROADMAP` (üst klasör boş).

## Manifest özeti

| Ne | Değer |
|---|---|
| Dosya | 4 563, 121 MB |
| Ağaç sha256 | `1d3eb1db96e4…` (koşu sürerken ölçüldü; taşıma günü yeniden çıkarılır) |
| Bağlantı (junction), okunamayan | 0, 0 |
| git | HEAD `8fac23ba`; 159 commit'siz değişiklik, 18 itilmemiş commit, 1 zula, bağlı iş ağaçları |

Aracın "sürüm kapısı izi" uyarısı `eko/tasima.py` içindeki desenin kendisinden geliyor; bu depoda sürüm kapısı yok.
Aracın referans sayacı 200'de doluyor (197'si `.yolharitasi/` çalışma durumu), bu yüzden dış dosyalar ayrıca sayıldı.

## Eski yolu gösteren yerler

| Yer | Satır | Taşımada yapılacak |
|---|---|---|
| `~/.claude/settings.json` | 9 (8'i `hooks/yh_kanca.py`) | yeni yola çevrilir |
| `~/.claude-varez-ikinci/settings.json` | 8 | yeni yola çevrilir |
| `~/.claude.json` | 3 | yeni yol için proje kaydı açılır; eskisi zararsız |
| `~/.claude/yh-kurulum.json` | 1 | yeni yerden kurulum yenilenir |
| Görev `\yh-ekip-dinle` | `yh.py` ve `--kok` | görev yeni yolla güncellenir (önce XML yedeği) |
| `.git/config` | 2 birleştirme sürücüsü | yeni yola çevrilir (1 satır daha: dizüstünün uzak adresi, bu makinenin yolu değil) |
| `.claude/settings.local.json` | 2 | yeni yola çevrilir |
| `.yolharitasi.toml` | `klon_klasoru` | değişmez: laptop klonunun yolu (katılım kartı) |
| `~/.yolharitasi/makineler.toml` | `kok` | hangi makinenin kopyası olduğu bakılıp düzeltilir |
| Claude hafızası `~/.claude/projects/c--Projeler-yol-haritasi/memory` | 14 dosya | `C--VAREZ-SIRKET-00-YOL-HARITASI-ROADMAP` altına kopyalanır (ikinci hesapta varsa o da) |
| git'te izlenen dosyalar | 66 | karar, sorun, rapor ve belgeler tarihçe; hiçbiri değişmez |

Plugin kayıtlarında eski yol yok. Masaüstü kısayollarında eşleşme çıkmadı. `~/.claude/skills` altında depoya bağlantı yok.
Dizüstünün masaüstüne `ssh` ile eski yoldan bağlanıp bağlanmadığı buradan görülemez: taşımadan sonra dizüstünde bakılır.

## Taşıma günü sırası

1. Koşu durdurulur (`yh kos dur --kisi`), `yh-ekip-dinle` görevi devre dışı bırakılır, bu depodaki bütün Claude ve VS Code pencereleri kapatılır.
2. Commit'siz değişiklikler commit'lenir (`projeler/` altında kişisel bilgi uyarısı var: önce bakılır), push, `git bundle --all`.
3. Oturum **depo dışından** açılır. Manifest yeniden çıkarılır, `tasima.kopyala` (yedek + hedef, ağaç özeti üç yerde eşit).
4. Yukarıdaki yollar çevrilir; `git worktree repair`; `git log --all` ve `git status` iki yerde karşılaştırılır.
5. Yeni yerde test, `yh kos durum`, kanca denemesi; görev açılır. Eski klasör silinmez (karantina ayrı onay).

Geri dönüş: ayar dosyaları ve görev XML yedeğinden döner, eski klasör kullanılır.

## Hazırlık durumu (2026-12-11)

- Adım 1: koşu durmuş (`DUR dur isteği`). `yh-ekip-dinle` görevi **hâlâ açık**: devre dışı bırakma kişiye kaldı
  (`schtasks /Change /TN "\yh-ekip-dinle" /DISABLE`). Bu VS Code penceresi kapatılacak.
- Adım 2: harita notları commit'lendi ve push edildi (`1eeb0d25`); ağaç temiz, itilmemiş commit 0.
  `git bundle --all` → `C:\VAREZ-SIRKET\90-YEDEKLER\yol-haritasi-2026-12-11.bundle` (36 MB, `verify` geçti).
- Hedef `C:\VAREZ-SIRKET\00-YOL-HARITASI\` boş. Kopya yedeği için `90-YEDEKLER\` altında yeni, boş bir klasör verilir.
- Adım 4 için ek: zula 1 (`stash@{0}`), iş ağaçları 8 (`C:\Projeler\yh-op` ve geçici klasörlerdekiler);
  `git worktree repair` hepsine yeni yolu yazar, geçici klasördekiler sonra `git worktree prune` ile temizlenebilir.
- Adım 3–5 bu depodan açılan oturumda yapılamaz: kanca her istemde `.yolharitasi/` yazar, `kopyala` kaynak değişince durur.

## Taşıma sonucu (2026-12-11, adım 3–5)

- Adım 3: oturum depo dışından (`C:\VAREZ-SIRKET`). Yeni manifest: 5 620 dosya, 125 MB, ağaç `e3a32b57ed3a…`, bağlantı 0.
  Manifest ve yedek `C:\VAREZ_BACKUPS\tasima\2026-12-11\` altında (`90-YEDEKLER\README.md` kuralı). Kaynak ve yedek
  manifestle birebir. Hedefte 3 fark, yalnız türetilmiş git verisi: kopyadan sonra VS Code GitLens depoyu açtı
  (`.git/gk/config` erişim zamanı, `.git/objects/info/commit-graphs/*`). `git commit-graph verify` ve `git fsck` temiz.
- Adım 4: iki `settings.json` (9 + 8 satır), `yh-kurulum.json` (iki hesap, kurulum yeni yerden `--guncelle` ile
  yenilendi), `~/.claude.json` yeni proje kaydı, görev `\yh-ekip-dinle`, `.git/config` iki birleştirme sürücüsü,
  `.claude/settings.local.json` yeni yola çevrildi. `.yolharitasi.toml` `klon_klasoru` ve `makineler.toml` `kok` laptop'un
  klonu (katılım kartında `git clone` hedefi): değişmedi (önce yanlışlıkla çevrilip `fd84eb5c` sonrası geri alındı). Hafıza 14 dosya `c--VAREZ-SIRKET-00-YOL-HARITASI-ROADMAP` altına kopyalandı (ikinci hesapta
  hafıza yok). `git worktree repair`: 8 iş ağacı yeni yolu gösteriyor. `git log --all` iki yerde eşit (1 907 satır);
  `git status` iki yerde aynı. Ayar ve görev yedekleri: `C:\VAREZ_BACKUPS\tasima\2026-12-11\ayarlar\`.
- Adım 5: unittest 4 267 test, 1 başarısız: `test_depo_dizini_sinirda` (`hafiza/00_INDEX.md` 18 488 > 18 432 bayt),
  eski yerde de aynı şekilde düşüyor; taşımadan bağımsız. `yh kos durum`, kanca (`istek`), durum satırı yeni yoldan
  çalışıyor. Görev açıldı (Ready). Eski klasör `C:\Projeler\yol-haritasi` yerinde; karantina ayrı onay.
- Açık: laptop'ta `ssh` ile eski yola bağlantı bakılmadı; bundle
  `90-YEDEKLER\` içinde, oradaki README yedeği `C:\VAREZ_BACKUPS` ister.
