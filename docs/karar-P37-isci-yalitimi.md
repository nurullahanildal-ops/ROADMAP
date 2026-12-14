# Karar notu — P37: Windows'ta işçi yalıtımı

Tarih: 2026-12-14 · Makine: laptop (Windows 11 Home, `EditionID = Core`) · Dal: `yh/p37-yalitim` (taban `yh/p03-ajan-motoru`)

## Bağlam

İşçi süreci (P03: `claude` ya da `opencode`) bugüne kadar sınırsız başlıyordu: depo köküne, ana dala, kullanıcı klasörlerine
yazabiliyor, süre aşımında yalnız ana süreç öldürülüyor (çocukları kalıyordu), bellek ve süreç sayısı sınırı yoktu.

Masaüstündeki yalıtım taslağı (`yh/yerel/omniroute-isci-taslak`) GitHub'a gönderilmediği için bu makineye ulaşmadı. Bu paket
**sıfırdan** kuruldu; taslakla karşılaştırma yapılmadı. Masaüstü bağlanınca iki yaklaşım karşılaştırılmalı.

## Bu makinede denenenler (yönetici izni, yeni kullanıcı, Windows özelliği ya da kurulum OLMADAN)

| seçenek | sonuç |
|---|---|
| (a) yetkisi kısıtlı yerel kullanıcı + klasör izinleri | **Denenmedi:** yeni kullanıcı açmak yönetici ister (kural: yapma, listele). Yerine aynı amaca kullanıcısız yol bulundu (aşağıda: Düşük bütünlük düzeyi). |
| (b) Job Object (ctypes) | **Çalışıyor.** İç içe Job Object kabul edildi (Python bir işin içindeyken de). `TerminateJobObject` ata + torunu kapattı (torun pid'i ardından yaşamıyordu). `ActiveProcessLimit = 1` iken yeni süreç açılamadı (WinError 1816). `JobMemoryLimit` konabildi. |
| (b′) Düşük bütünlük düzeyi (Low IL, kullanıcısız) | **Çalışıyor.** Süreç kendi jetonunu `S-1-16-4096`'ya indirdi (`SetTokenInformation(TokenIntegrityLevel)`, yönetici gerekmez). Gerçek deneme: depo (`C:\Projeler\yh-wt\p37`), `%USERPROFILE%\Documents`, `%TEMP%` ve etiketsiz bir klasöre yazma **PermissionError (13)** ile engellendi; `icacls /setintegritylevel (OI)(CI)L` ile etiketlenen klasöre yazma geçti. |
| (c) Windows Sandbox | **Yok:** Home sürümünde Windows Sandbox / Hyper-V bulunmaz. |
| (c) WSL (`YH-Worker`) | **Seçilmedi:** dağıtım var (kısıtlı Ubuntu 24.04) ama arka plandaki yetkisiz kabuktan `wsl.exe` komutu reddediliyor (yalnız yönetici penceresinden çalışıyor); içinde yh, Claude Code, OpenCode kurulu değil. İşçiyi oraya taşımak kurulum ister. |

## Seçim

**Windows'ta: Job Object + Düşük bütünlük düzeyi (b + b′).** Başka sistemde ya da düzenek kurulamazsa yedek: **bekçi**.

- Dosya: işçi, `python -m yolharitasi.yalitim dusuk -- <komut>` ara sürecinden başlar. Ara süreç kendini Düşük'e indirir,
  işçi Düşük düzeyi devralır. Yazılabilir yalnız Düşük etiketlenen klasörler: işin kendi iş ağacı (`ayar.is_agaci`) ve bu
  koşuya açılan geçici klasör (`TEMP` / `TMP` buraya). Depo kökü, ana dal, kullanıcı klasörleri Orta düzeyde kalır: işletim
  sistemi yazmayı reddeder ("no write up").
- Sınırlar: ara süreç askıda başlar (`CREATE_SUSPENDED`), Job Object'e bağlanır, sonra sürer. Bellek (`bellek_mb`, 4096),
  süreç sayısı (`surec`, 64), iş kapanınca bütün ağaç ölür. Süre aşımında (`[kos] oturum_sn`) `TerminateJobObject` bütün
  ağacı kapatır, çıkış 124.
- Düşürülemezse ya da iş nesnesi kurulamazsa işçi **başlamaz** (yalıtımsız işçi koşmaz).
- Açıkken işçi yalnız bir iş ağacında başlar; iş ağacı yoksa başlamaz (depo kökü yazılabilir olurdu).

Gerekçe: bu makinede (Home) yönetici izni olmadan gerçekten çalışan, işletim sisteminin zorladığı tek yol bu. (a)'nın
amacına (iş ağacı dışına yazamama) yeni kullanıcı açmadan ulaşıyor; (b)'nin sınırlarını da veriyor.

Bekçi (`BekciArka`): süre sınırı (süreç grubu / `taskkill /T`) ve korunan yerlerde değişiklik görünce işi durdurma. Yazmayı
önlemez, işi durdurur; işçinin tek yazar olmadığı yerde (koşu sürücüsü de depoya yazar) yanlış alarm verebilir. Gerçek
yalıtım sayılmaz.

## P04 bağlantısı

`yalitim.yalitim_var(ayar=None) -> bool`: bu makinede Windows düzeneği gerçek sınamadan geçerse (Düşük düzeyli ara süreç Job
Object içinde etiketli klasöre yazabiliyor, etiketsizine yazamıyor) True. `ayar` verilirse `[kos.yalitim] acik = true` da
şart. Bekçi ve uygulanmayan ağ sınırı True yaptırmaz. Bu makinede sonuç: **True**. `yh yalitim [--json]` durumu gösterir.

## Yapılmayanlar (izin / kurulum ister; kişiye bırakıldı)

1. **Ağ sınırı** (yalnız model adresi + izinli paket kaynakları): Windows Güvenlik Duvarı'nda programa / kullanıcıya özel giden
   kural ya da WFP filtresi gerekir; ikisi de yönetici ister. AppContainer yönetici istemez ama yerel adrese (OmniRoute
   `127.0.0.1:20128`, LM Studio `:1234`) erişimi de keser (geri döngü muafiyeti yönetici ister). Şimdilik `[kos.yalitim] ag`
   listesi yalnız bildirilir; `yalitim_durumu()["ag"] = False`.
2. (a) yetkisi kısıtlı yerel kullanıcı: yönetici ile `net user` + klasör ACL'leri.
3. (c) WSL'de işçi: yönetici penceresinden `wsl` çağrısı ve dağıtıma yh / Claude Code / OpenCode kurulumu.
4. Windows Sandbox: Pro / Enterprise sürüm gerekir.

## Bilinen sınırlar

- Gerçek `claude` / `opencode` işçisi Düşük düzeyde **denenmedi** (ağ + maliyet). Bu motorlar kendi ayar / önbellek
  klasörüne yazmak ister (ör. Claude Code oturum kaydı `~/.claude/projects`). Gerekirse o klasör `[kos.yalitim] yazilabilir_ek`
  ile Düşük etiketlenir; bu, o klasörü öbür Düşük süreçlere de açar (kişinin bilerek seçeceği bir genişletme).
- İşçi iş ağacında `git commit` yaparsa ana deponun `.git` klasörüne yazmak ister; Düşük düzeyde reddedilir. Bugünkü akışta
  commit'i sürücü yapar.
- Bekçi yolu bu makinede de sınandı (testlerde zorla seçildi); Linux'ta yerelde koşulamadı (bu makinede Linux kabuğu yok),
  testler orada da atlanmadan bekçiyle koşacak biçimde yazıldı.
