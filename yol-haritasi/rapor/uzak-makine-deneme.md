# Uzak makine gerçek deneme (MOT-KOS-105e)

2026-12-04. Ana makine (Windows 11) + ikinci makine (Windows dizüstü, kablo ile yerel ağ, SSH anahtarla). F-0060 özelliğinin
ilk gerçek denemesi: sahte ssh yok, gerçek `ssh.exe`, gerçek uzak git, gerçek `claude -p`.

## Kurulum

- `~/.yolharitasi/makineler.toml`: bir makine (`ad = "laptop"`, `ssh` = `~/.ssh/config` takma adı, `kok`, `cikti`, `yuva = 1`).
- Proje: `[kos] makineler = ["laptop"]` deneme boyunca açık; sonra kapatıldı (K-0271: sonra açılır). `makineler.toml` duruyor.
- `yh makine kur laptop --onay`: uzak klasör + çıktı klasörü + boş git deposu + `receive.denyCurrentBranch updateInstead`,
  yerelde `laptop` git uzağı + `core.sshCommand` (sistem OpenSSH). Hepsi ilk seferde kuruldu.
- Uzak kök boş kalıyor (`kur` dal itmiyor): `git push laptop HEAD:master` ile dolduruldu.
- Uzakta `claude.exe` vardı ama kullanıcı PATH'inde değildi; kişi onayıyla kullanıcı PATH'ine `%USERPROFILE%\.local\bin` eklendi.

## Sonuç

| Adım | Sonuç |
| --- | --- |
| `yh makine denetle laptop` | **hazır** 8/8 (ssh, git, Python 3.14, Node 24, claude, claude girişi, yh 0.1.0, tomllib) |
| `yh uzak laptop -- py -3 -m unittest …` (6 test dosyası) | **tamam**, çıkış 0, uzakta 55 test OK (22,7 sn), dal `yh/uzak/deneme-105e` |
| Uzak yuva işi (MOT-KOS-105f, `uzak_yuva.calistir`, sonnet / low) | **tamam**, çıkış 0, 13 sn; uzak commit `392afa78` (`Yh-Makine: laptop`) iş ağacına ileri sarıldı |

## Gerçek denemenin bulduğu hatalar (bu maddede düzeltildi)

Sahte ssh ile yapılan testler (105a-105d) bunların hiçbirini yakalamadı.

1. **Yanlış `ssh`.** `uzak_ssh` PATH'teki `ssh`'i çağırıyordu; Windows'ta Git'in `ssh.exe`'si önde çıkıyor ve Windows anahtar
   ajanını görmüyor: `Permission denied (publickey)`. `makine kur` git için zaten sistem OpenSSH kullanıyordu. Düzeltme:
   `uzak_ssh.ssh_komutu()` Windows'ta `C:/Windows/System32/OpenSSH/ssh.exe`, yoksa PATH.
2. **Asıl hata gizleniyordu.** Neden olarak stderr'in ilk satırı yazılıyordu; o satır OpenSSH'nin "post-quantum" uyarısı.
   Düzeltme: `uzak_ssh.hata_ozeti()` `**` / `warning:` satırlarını atlar.
3. **CLIXML hata metnini yutuyordu.** Uzak PowerShell hatası `<S S="Error">` içinde geliyor, süzgeç bloğu tümden siliyordu: neden
   boş. Düzeltme: hata akışı düz metne çevrilip korunur, ilerleme kaydı atılır.
4. **`denetle` kurulumdan önce çalışmıyordu.** Kök yokken `Set-Location` düşüyor, rapor "SSH bağlantısı eksik" diyordu.
   Düzeltme: denetim kökü kendisi yoklar; kök yoksa `yh` satırı "proje kökü yok (yh makine kur)", kök boşsa "yerelden it".
5. **Python hiç bulunmuyordu.** `-notmatch '\WindowsApps\'` .NET regex'te geçersiz (sonda tek `\`), hata sessizce yutuluyordu.
   Düzeltme: `'\\WindowsApps\\'`.
6. **`yh uzak` hiç çalışmıyordu.** Alt komutun `komut` argümanı üst düzey `komut` alanını eziyordu:
   `TypeError: unhashable type: 'list'`. Düzeltme: `dest="uzak_komut"`.
7. **Uzak git adresi Windows'ta bozuk.** `ssh://laptop/C:/…` uzakta `/C:/…` olarak gidiyor, depo bulunamıyordu. Düzeltme:
   sürücülü yolda scp biçimi `laptop:C:/…`; `kur` eski adresi görürse yenisine çevirir.
8. **Uzak yuva bu depoda hiç çalışamazdı.** Gizli bilgi kapısı her itişte 24 bulgu veriyor (14 içerik terimi, 10 ev yolu; anahtar
   ya da `.env` yok). `yh uzak`ın `--gizli-izin` seçeneği var, uzak yuvanın yoktu: iş sessizce yerelde yürürdü. Kişi kararı
   (K-0273): makine başına kalıcı onay `gizli_izin = true` (`makineler.toml`); `yh uzak` ve uzak yuva ikisi de okur.

Testler: `tests/test_uzak_105e.py` (sahte çalıştırıcı, gerçek ağ yok).

## Açık kalanlar (ayrı madde)

- Uzak günlükte yerel komutun stderr'i PowerShell'de `NativeCommandError` olarak sarılıyor (gürültü; çıkış kodu doğru).
- Uzak `claude` sürümü yerelden eski olabilir: `sonnet` takma adı uzakta başka modele gidiyor (deneme: uzakta 2.1.191,
  `claude-sonnet-4-6`). `denetle` sürüm farkını göstermiyor.
- `makine kur` uzak kökü boş bırakıyor; ilk itme elle.
