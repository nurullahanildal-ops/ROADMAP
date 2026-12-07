#Requires -RunAsAdministrator
<#
.SYNOPSIS
    Gitea LAN guvenlik duvari kurallari.
.DESCRIPTION
    3000 (HTTP) ve 2222 (SSH) portlarina gelen baglantilari yalnizca
    laptop ([eko] laptop_ip) ve yerel makineden (loopback) kabul eder. Diger tum
    kaynaklari Windows guvenlik duvarinin varsayilan "gelen reddi" kapatir;
    bu yuzden dar kapsamli bir IZIN kurali yeterlidir (acik blok kurali
    kullanilmaz: Windows'ta Block, Allow'u yener ve izinli kaynagi da keserdi).
    Router/NAT uzerinde port yonlendirme YAPILMAZ: servis yalniz LAN'da gorunur.

    Varsayilan mod KURUdur (dry-run): hicbir sey degistirilmez, yalniz gosterilir.
    Gercek uygulama icin: .\guvenlik-duvari.ps1 -Kur
.PARAMETER Kur
    Kurallari gercekten yazar; her adim icin onay istenir.
.PARAMETER Kaldir
    Bu betigin yazdigi kurallari siler (kuru modda yalniz gosterir).
.PARAMETER LaptopIp
    Izin verilen laptop adresi; verilmezse [eko] laptop_ip.
.PARAMETER AyarYolu
    Okunacak .yolharitasi.toml; verilmezse depo kokundeki.
#>

param(
    [switch]$Kur,
    [switch]$Kaldir,
    [string]$LaptopIp,
    [string]$AyarYolu
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Kisiye ozel deger betikte durmaz: parametre ya da depo kokundeki .yolharitasi.toml [eko] (K-0403).
function Eko-Oku {
    param([string]$yol, [string]$anahtar)
    if (-not (Test-Path -LiteralPath $yol)) { return '' }
    $bolum = ''
    foreach ($s in Get-Content -LiteralPath $yol -Encoding UTF8) {
        if ($s -match '^\s*\[([^\]]+)\]') { $bolum = $Matches[1] }
        elseif ($bolum -ceq 'eko' -and $s -cmatch ('^\s*' + $anahtar + '\s*=\s*(?:''([^'']*)''|"([^"\\]*)")')) {
            return "$($Matches[1])$($Matches[2])"
        }
    }
    return ''
}

# Deger yoksa kuru modda yer tutucu kalir, gercek uygulamada durur. Bicimsiz deger her modda durur.
function Eko-Deger {
    param([string]$verilen, [string]$anahtar, [string]$desen)
    $deger = $verilen
    if (-not $deger) { $deger = Eko-Oku $AyarYolu $anahtar }
    if (-not $deger) {
        if ($Kur) { throw "Ayar yok: $anahtar (.yolharitasi.toml [eko] ya da betik parametresi)" }
        return "<$anahtar>"
    }
    if ($deger -cnotmatch $desen -or $deger -eq '0.0.0.0') { throw "Gecersiz ayar: $anahtar = $deger" }
    return $deger
}

if (-not $AyarYolu) { $AyarYolu = Join-Path $PSScriptRoot '..\..\.yolharitasi.toml' }
$IP_DESENI = '^((25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)$'

# -- Sabitler ------------------------------------------------------------------
# Kaldirma adres istemez.
$LAPTOP_IP   = ''
if (-not $Kaldir) { $LAPTOP_IP = Eko-Deger $LaptopIp 'laptop_ip' $IP_DESENI }
# Yerel erisim (127.0.0.1 / ::1) kurala yazilmaz: Windows guvenlik duvari geri dongu trafigini suzmez ve
# New-NetFirewallRule -RemoteAddress geri dongu adresini reddeder (HRESULT 0x80070057, 2026-12-07).
$IZINLI      = @($LAPTOP_IP)   # gelen baglantiya izin verilen kaynaklar
$HTTP_PORT   = 3000
$SSH_PORT    = 2222
$KURAL_GRUP  = 'Gitea LAN'
$PORTLAR     = @(
    @{ Ad = 'Gitea-LAN-HTTP'; Port = $HTTP_PORT; Aciklama = 'Gitea HTTP (LAN)' },
    @{ Ad = 'Gitea-LAN-SSH';  Port = $SSH_PORT;  Aciklama = 'Gitea SSH (LAN)' }
)
# ------------------------------------------------------------------------------

function Yaz { param($renk, $mesaj) Write-Host $mesaj -ForegroundColor $renk }

function Adim {
    param([string]$baslik, [scriptblock]$eylem)
    if (-not $Kur) {
        Yaz Cyan "  [KURU] $baslik"
        return
    }
    Yaz Yellow "  > $baslik"
    & $eylem
}

function Onayla {
    param([string]$soru)
    $yanit = Read-Host "`n$soru [e/h]"
    if ($yanit -notmatch '^[eE]') { throw "Kullanici iptali." }
}

function MevcutuKaldir {
    param([string]$ad)
    # Ayni adda kural varsa sil (yeniden calistirmada ikileme yok).
    $var = Get-NetFirewallRule -DisplayName $ad -ErrorAction SilentlyContinue
    if ($var) {
        Adim "Mevcut kural siliniyor: $ad" {
            Remove-NetFirewallRule -DisplayName $ad -ErrorAction Stop
        }
    }
}

# -- 0. On kontrol -------------------------------------------------------------
if (-not $Kur) {
    Yaz Magenta "=== KURU CALISTIRMA (dry-run) ==="
    Yaz Magenta "    Gercek uygulama icin: .\guvenlik-duvari.ps1 -Kur"
    Yaz Magenta ""
}

if ($Kur) {
    $isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
        [Security.Principal.WindowsBuiltinRole]::Administrator)
    if (-not $isAdmin) {
        Yaz Red "HATA: Yonetici ayricaligi gerekli. PowerShell'i yonetici olarak calistir."
        exit 1
    }
}

# -- Kaldirma modu -----------------------------------------------------------
if ($Kaldir) {
    Yaz White "`nKurallar kaldirilacak (grup: $KURAL_GRUP):"
    foreach ($p in $PORTLAR) {
        $ad = "$($p.Ad)-izin"
        Yaz Gray "     $ad"
        MevcutuKaldir $ad
    }
    Yaz White ""
    if ($Kur) { Yaz Green "=== KALDIRMA TAMAMLANDI ===" }
    else      { Yaz Magenta "=== KURU KALDIRMA TAMAMLANDI ===" }
    return
}

# -- 1. Ozet -------------------------------------------------------------------
Yaz White "`n1. Guvenlik duvari politikasi:"
Yaz Gray  "     Izin verilen kaynaklar : $($IZINLI -join ', ')"
Yaz Gray  "     Portlar                : $HTTP_PORT (HTTP), $SSH_PORT (SSH)"
Yaz Gray  "     Yon                    : Inbound (gelen), Protokol TCP"
Yaz Gray  "     Diger kaynaklar        : Windows varsayilan gelen reddi kapatir"
Yaz Gray  "     Port yonlendirme       : YOK (router/NAT'ta delik acilmaz)"

# -- 2. Mevcut genis kural taramasi ------------------------------------------
# Default-deny yalniz BASKA bir "izin ver (any)" kurali yoksa gecerlidir.
# Bu portlara dokunan, bizim disimizda etkin IZIN kurali varsa uyar.
Yaz White "`n2. Mevcut genis izin kurallari taraniyor..."
foreach ($p in $PORTLAR) {
    $benimAd = "$($p.Ad)-izin"
    $digerler = Get-NetFirewallRule -Direction Inbound -Action Allow -Enabled True -ErrorAction SilentlyContinue |
        Where-Object { $_.DisplayName -ne $benimAd } |
        Where-Object {
            $pf = $_ | Get-NetFirewallPortFilter -ErrorAction SilentlyContinue
            $pf -and $pf.Protocol -eq 'TCP' -and ($pf.LocalPort -eq "$($p.Port)" -or $pf.LocalPort -eq 'Any')
        }
    if ($digerler) {
        Yaz Yellow "    UYARI: TCP $($p.Port) portuna dokunan baska IZIN kurallari var:"
        foreach ($d in $digerler) { Yaz Yellow "      - $($d.DisplayName)" }
        Yaz Yellow "    Bu kurallar erisimi genisletebilir; gerekiyorsa elle kapat."
    } else {
        Yaz Gray   "    TCP $($p.Port): temiz (baska genis izin kurali yok)."
    }
}

# -- 3. Kurallar -------------------------------------------------------------
Yaz White "`n3. Yazilacak izin kurallari:"

if ($Kur) { Onayla "Gitea LAN guvenlik duvari kurallari yazilsin mi?" }

foreach ($p in $PORTLAR) {
    $izinAd = "$($p.Ad)-izin"

    Yaz Gray "`n     [$($p.Port)] $($p.Aciklama)"
    Yaz Gray "       izin : $izinAd  <-  $($IZINLI -join ', ')"

    MevcutuKaldir $izinAd

    Adim "Izin kurali: $izinAd (TCP $($p.Port), yalniz $($IZINLI -join '/'))" {
        New-NetFirewallRule `
            -DisplayName $izinAd `
            -Group $KURAL_GRUP `
            -Direction Inbound `
            -Action Allow `
            -Protocol TCP `
            -LocalPort $p.Port `
            -RemoteAddress $IZINLI `
            -Profile Any `
            -Description "$($p.Aciklama) -- yalniz laptop" `
            -ErrorAction Stop | Out-Null
    }
}

# -- 3b. Dogrulama -------------------------------------------------------------
# NetSecurity cmdlet'leri betigin $ErrorActionPreference ayarini gormez: hata verip yine de
# "TAMAMLANDI" yazilabiliyordu (2026-12-07). Kurallar gercekten var mi, bakilir.
if ($Kur) {
    foreach ($p in $PORTLAR) {
        $izinAd = "$($p.Ad)-izin"
        if (-not (Get-NetFirewallRule -DisplayName $izinAd -ErrorAction SilentlyContinue)) {
            Yaz Red "HATA: kural yazilmadi: $izinAd"
            exit 1
        }
    }
}

# -- 4. Ozet -------------------------------------------------------------------
Yaz White ""
if ($Kur) {
    Yaz Green "=== GUVENLIK DUVARI TAMAMLANDI ==="
    Yaz Green "  Kurallari gor : Get-NetFirewallRule -Group '$KURAL_GRUP'"
    Yaz Green "  Kaldir        : .\guvenlik-duvari.ps1 -Kur -Kaldir"
    Yaz Green "  Erisim        : yalniz $LAPTOP_IP (yerel erisim kuralsiz acik)"
} else {
    Yaz Magenta "=== KURU CALISTIRMA TAMAMLANDI ==="
    Yaz Magenta "  Yukaridaki kurallar gercek uygulamada yazilacak."
    Yaz Magenta "  Gercek uygulama icin: .\guvenlik-duvari.ps1 -Kur"
}
