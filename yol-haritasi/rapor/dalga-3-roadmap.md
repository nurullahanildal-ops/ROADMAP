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
| `.yolharitasi.toml` | `klon_klasoru` | yeni yola çevrilir |
| `~/.yolharitasi/makineler.toml` | `kok` | hangi makinenin kopyası olduğu bakılıp düzeltilir |
| Claude hafızası `~/.claude/projects/c--Projeler-yol-haritasi/memory` | 14 dosya | `C--VAREZ-SIRKET-00-YOL-HARITASI-ROADMAP` altına kopyalanır (ikinci hesapta varsa o da) |
| git'te izlenen dosyalar | 66 | karar, sorun, rapor ve belgeler tarihçe; yalnız `.yolharitasi.toml` değişir |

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
