#Requires -RunAsAdministrator
<#
.SYNOPSIS
    Gitea Windows servisi kurulum betiği.
.DESCRIPTION
    Varsayilan mod KURUdur (dry-run): hicbir sey degistirilmez, yalniz gosterilir.
    Gercek kurulum icin: .\kur.ps1 -Kur
    Kurulu makinede yalniz baslatici gorevi icin: .\kur.ps1 -Kur -YalnizBaslatici
    Kurulu makinede yalniz adres ayari icin: .\kur.ps1 -Kur -YalnizAyar
.PARAMETER Kur
    Gercek kurulum; her adim icin onay istenir.
.PARAMETER LanIp
    Laptop'un baglandigi masaustu adresi; verilmezse [eko] lan_ip.
.PARAMETER KurulumKok
    Kurulum klasoru (son parcasinda 'gitea' gecer); verilmezse [eko] gitea_klasor.
.PARAMETER AyarYolu
    Okunacak .yolharitasi.toml; verilmezse depo kokundeki.
.PARAMETER YalnizBaslatici
    Indirme, kopyalama ve app.ini atlanir (SECRET_KEY ezilmez); yalniz baslat.ps1 + gorev kurulur.
.PARAMETER YalnizAyar
    Indirme, kopyalama ve gorev kaydi atlanir; kurulu app.ini'nin [server] adres satirlari yazilir,
    Gitea yeniden baslatilir ve satirlar dosyadan geri okunarak dogrulanir.
#>

param([switch]$Kur, [switch]$YalnizBaslatici, [switch]$YalnizAyar,
      [string]$LanIp, [string]$KurulumKok, [string]$AyarYolu)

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
# Klasorun mirasi kesilir (icacls): surucu koku ve 'gitea' gecmeyen klasor kabul edilmez.
$KLASOR_DESENI = '^[A-Za-z]:(\\[A-Za-z0-9_-][A-Za-z0-9 _.-]*)*\\[A-Za-z0-9_-]*[Gg][Ii][Tt][Ee][Aa][A-Za-z0-9_-]*$'

# ── Sabitler ──────────────────────────────────────────────────────────────────
$GITEA_SURUMU    = '1.22.6'
# SHA256 resmi surum dosyasindan (2026-12-07, kisi onayi K-0347):
#   https://github.com/go-gitea/gitea/releases/download/v1.22.6/gitea-1.22.6-windows-4.0-amd64.exe.sha256
#   (dl.gitea.com/gitea/1.22.6/ ayni dosyayi verir.) Surum degisirse bu deger de degisir.
$GITEA_SHA256    = '8ad9571723ffb703aba7310ce05ada26851b97234aad89d79b4ba8eec7f400ba'
$INDIRME_URL     = "https://dl.gitea.com/gitea/$GITEA_SURUMU/gitea-$GITEA_SURUMU-windows-4.0-amd64.exe"
$KURULUM_KOK     = Eko-Deger $KurulumKok 'gitea_klasor' $KLASOR_DESENI
$EXE             = "$KURULUM_KOK\gitea.exe"
$CONF_DIZIN      = "$KURULUM_KOK\custom\conf"
$CONF            = "$CONF_DIZIN\app.ini"
$VERI_KOK        = "$KURULUM_KOK\veri"
$SQLITE_DB       = "$VERI_KOK\gitea.db"
$DEPO_KOK        = "$VERI_KOK\repos"
$LOG_DIZIN       = "$KURULUM_KOK\log"
$LFS_KOK         = "$VERI_KOK\lfs"
$HTTP_PORT       = 3000
$SSH_PORT        = 2222
$LAN_IP          = Eko-Deger $LanIp 'lan_ip' $IP_DESENI   # laptop'un baglandigi adres
$SSH_KULLANICI   = 'git'         # yazilmazsa Gitea'yi calistiran Windows hesabi olur
$SERVIS_ADI      = 'gitea'    # eski servis (EKO-GIT-16: SYSTEM altinda 4551); varsa kaldirilir
$GOREV_ADI       = 'gitea-baslat'
$BASLATICI_KAYNAK = Join-Path $PSScriptRoot 'baslat.ps1'
$BASLATICI       = "$KURULUM_KOK\baslat.ps1"
# ──────────────────────────────────────────────────────────────────────────────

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

# Kurulu app.ini ezilmez (SECRET_KEY ve Gitea'nin yazdigi anahtarlar kalir); yalniz [server] adres satirlari yenilenir.
function Sunucu-Ayarla {
    param([string[]]$satirlar, [System.Collections.IDictionary]$ayarlar)
    $bolum = ''
    $bulundu = $false
    foreach ($s in $satirlar) {
        if ($s -match '^\s*\[(.+)\]\s*$') { $bolum = $Matches[1] }
        # [A-Z] kullanma: tr-TR kulturunde -match 'I' harfini araliga almaz
        elseif ($bolum -eq 'server' -and $s -match '^\s*([^=]+?)\s*=' -and $ayarlar.Contains($Matches[1])) { continue }
        $s
        if ($s -match '^\s*\[server\]\s*$') {
            $bulundu = $true
            foreach ($a in $ayarlar.Keys) { "$a = $($ayarlar[$a])" }
        }
    }
    if (-not $bulundu) { throw "app.ini icinde [server] bolumu yok." }
}

if ($YalnizAyar -and $YalnizBaslatici) { throw "-YalnizAyar ve -YalnizBaslatici birlikte verilmez." }

# ── 0. On kontrol ─────────────────────────────────────────────────────────────
if (-not $Kur) {
    Yaz Magenta "═══ KURU CALISTIRMA (dry-run) ═══"
    Yaz Magenta "    Gercek kurulum icin: .\kur.ps1 -Kur"
    Yaz Magenta ""
}

if ($GITEA_SHA256 -eq '') {
    Yaz Red    "UYARI: GITEA_SHA256 sabiti bos."
    Yaz Red    "       kur.ps1 icerisindeki sabiti su adresten doldur:"
    Yaz Red    "       https://dl.gitea.com/gitea/$GITEA_SURUMU/"
    if ($Kur) { exit 1 }
    Yaz Yellow "  (kuru modda devam ediliyor)"
}

if ($Kur) {
    $isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
        [Security.Principal.WindowsBuiltinRole]::Administrator)
    if (-not $isAdmin) {
        Yaz Red "HATA: Yonetici ayricaligi gerekli. PowerShell'i yonetici olarak calistir."
        exit 1
    }
}

# ── 1. Dizinler ───────────────────────────────────────────────────────────────
Yaz White "`n1. Olusturulacak dizinler:"
foreach ($d in @($KURULUM_KOK, $CONF_DIZIN, $VERI_KOK, $DEPO_KOK, $LFS_KOK, $LOG_DIZIN)) {
    Yaz Gray "     $d"
    Adim "mkdir $d" { New-Item -ItemType Directory -Force -Path $d | Out-Null }
}

# gitea.exe yukseltilmis calisir (baslatici gorevi; gunluk dump gorevi SYSTEM). C:\ altindan miras izinle yonetici
# olmayan kullanici exe'yi / baslat.ps1'i degistirip yetki alabilir (S-0096). Miras kesilir; yalniz SYSTEM ve Administrators.
# SID: S-1-5-18 SYSTEM, S-1-5-32-544 Administrators.
Yaz White "`n1b. Erisim daraltilacak: $KURULUM_KOK (miras yok; SYSTEM + Administrators tam)"
Adim "icacls $KURULUM_KOK /inheritance:r" {
    icacls $KURULUM_KOK /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "icacls basarisiz: $KURULUM_KOK" }
}

if ($YalnizBaslatici) {
    Yaz White "`n2-4. Atlandi (-YalnizBaslatici): indirme, kopyalama, app.ini"
} else {

if ($YalnizAyar) {
    Yaz White "`n2-3. Atlandi (-YalnizAyar): indirme, kopyalama"
} else {

# ── 2. Indirme ────────────────────────────────────────────────────────────────
$gecici = "$env:TEMP\gitea-$GITEA_SURUMU-windows.exe"
Yaz White "`n2. Indirme:"
Yaz Gray  "     Surum: $GITEA_SURUMU"
Yaz Gray  "     URL  : $INDIRME_URL"
Yaz Gray  "     Hedef: $gecici"
Yaz Gray  "     SHA256: $(if ($GITEA_SHA256) { $GITEA_SHA256 } else { '<doldurulmadi>' })"

if ($Kur) {
    Onayla "Gitea $GITEA_SURUMU indirilsin mi?"
    Adim "Indir: $INDIRME_URL" {
        Invoke-WebRequest -Uri $INDIRME_URL -OutFile $gecici -UseBasicParsing
    }
    Adim "SHA256 dogrula" {
        $gercek = (Get-FileHash $gecici -Algorithm SHA256).Hash
        if ($gercek.ToUpper() -ne $GITEA_SHA256.ToUpper()) {
            throw "SHA256 uyusmadi!`n  Beklenen: $GITEA_SHA256`n  Gercek  : $gercek"
        }
        Yaz Green "    SHA256 gecti: $gercek"
    }
} else {
    Adim "Indir + SHA256 dogrula" {}
}

# ── 3. Kopyala ────────────────────────────────────────────────────────────────
Yaz White "`n3. gitea.exe kopyalanacak:"
Yaz Gray  "     $gecici  -->  $EXE"
Adim "Kopyala" { Copy-Item -Path $gecici -Destination $EXE -Force }

}  # -YalnizAyar degilse sonu

# ── 4. app.ini ────────────────────────────────────────────────────────────────
Yaz White "`n4. app.ini yazilacak: $CONF"

$APP_INI = @"
APP_NAME = Gitea -- LAN
RUN_MODE = prod

[server]
HTTP_PORT          = $HTTP_PORT
SSH_PORT           = $SSH_PORT
START_SSH_SERVER   = true
BUILTIN_SSH_SERVER_USER = $SSH_KULLANICI
SSH_DOMAIN         = $LAN_IP
DOMAIN             = $LAN_IP
ROOT_URL           = http://${LAN_IP}:$HTTP_PORT/
DISABLE_SSH        = false
LFS_START_SERVER   = true

[database]
DB_TYPE = sqlite3
PATH    = $SQLITE_DB

[repository]
ROOT = $DEPO_KOK

[lfs]
PATH = $LFS_KOK

[log]
MODE      = file
LEVEL     = info
ROOT_PATH = $LOG_DIZIN

[service]
DISABLE_REGISTRATION              = true
REQUIRE_SIGNIN_VIEW               = false
REGISTER_EMAIL_CONFIRM            = false
ENABLE_NOTIFY_MAIL                = false
ALLOW_ONLY_EXTERNAL_REGISTRATION  = false
ENABLE_CAPTCHA                    = false
DEFAULT_KEEP_EMAIL_PRIVATE        = true
DEFAULT_ALLOW_CREATE_ORGANIZATION = true
DEFAULT_ENABLE_TIMETRACKING       = true

[security]
INSTALL_LOCK = true
SECRET_KEY   = DEGISTIR_RASTGELE_UZUN_DEGER
"@

$ayarlar = [ordered]@{
    BUILTIN_SSH_SERVER_USER = $SSH_KULLANICI
    SSH_DOMAIN              = $LAN_IP
    DOMAIN                  = $LAN_IP
    ROOT_URL                = "http://${LAN_IP}:$HTTP_PORT/"
}

Adim "app.ini yaz (varsa yalniz [server] adres satirlari)" {
    if ($YalnizAyar -and -not (Test-Path $CONF)) { throw "app.ini yok: $CONF (once tam kurulum: .\kur.ps1 -Kur)" }
    if (Test-Path $CONF) {
        $yeni = Sunucu-Ayarla (Get-Content -Path $CONF -Encoding UTF8) $ayarlar
        Set-Content -Path $CONF -Value $yeni -Encoding UTF8
    } else {
        Set-Content -Path $CONF -Value $APP_INI -Encoding UTF8
        Yaz Yellow "    UYARI: app.ini icerisindeki SECRET_KEY degerini degistir."
    }
}

}  # -YalnizBaslatici sonu

# ── 4b. Yalniz ayar: yeniden baslat + dogrula ─────────────────────────────────
# Gitea app.ini'yi yalniz acilista okur; yazmak yetmez, yeniden baslatmak da yazmaz (EKO-GIT-24).
if ($YalnizAyar) {
    Yaz White "`n4b. Gitea yeniden baslatilacak (gorev: $GOREV_ADI) ve ayar dogrulanacak"
    Adim "Gitea'yi durdur" {
        Get-Process -Name gitea -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $EXE } |
            Stop-Process -Force -PassThru | Wait-Process -Timeout 30
        # Gorev hala 'Running' iken baslatma istegi yok sayilir (MultipleInstances IgnoreNew).
        for ($i = 0; $i -lt 30 -and (Get-ScheduledTask -TaskName $GOREV_ADI).State -eq 'Running'; $i++) {
            Start-Sleep -Seconds 1
        }
    }
    Adim "Start-ScheduledTask $GOREV_ADI" { Start-ScheduledTask -TaskName $GOREV_ADI }
    Adim "app.ini satirlarini geri oku" {
        $okunan = Get-Content -Path $CONF -Encoding UTF8
        foreach ($a in $ayarlar.Keys) {
            $desen = '^\s*' + $a + '\s*=\s*' + [regex]::Escape($ayarlar[$a]) + '\s*$'
            if (-not ($okunan -cmatch $desen)) { throw "app.ini'de satir yok: $a = $($ayarlar[$a])" }
            Yaz Green "    $a = $($ayarlar[$a])"
        }
    }
    Adim "Gitea yanit veriyor mu" {
        $surum = $null
        for ($i = 0; $i -lt 30 -and -not $surum; $i++) {
            Start-Sleep -Seconds 2
            try { $surum = (Invoke-RestMethod -Uri "http://localhost:$HTTP_PORT/api/v1/version").version } catch { }
        }
        if (-not $surum) { throw "Gitea 60 sn icinde yanit vermedi; bak: $LOG_DIZIN\baslat.log" }
        Yaz Green "    Gitea $surum calisiyor"
    }
    if ($Kur) { Yaz Green "`n=== AYAR UYGULANDI: SSH kullanicisi artik '$SSH_KULLANICI' ===" }
    exit 0
}

# ── 5. Baslatici gorevi ───────────────────────────────────────────────────────
# EKO-GIT-16: Windows servisi (SYSTEM) Uygulama Denetimi'ne takiliyor (sc.exe start 4551); guvenlik ayari
# degistirilmez. Kisinin yonetici oturumunda gitea.exe calisiyor: gorev oturum acilisinda bu kullanici adina,
# yukseltilmis (sifre saklanmaz) baslat.ps1'i kosar. baslat.ps1 korunan koke kopyalanir: yonetici olmayan
# kullanici yukseltilmis calisan betigi degistiremez (S-0096).
$kullanici = [Security.Principal.WindowsIdentity]::GetCurrent().Name
Yaz White "`n5. Oturum acilisinda baslatici gorevi kaydedilecek:"
Yaz Gray  "     Gorev    : $GOREV_ADI (tetik: $kullanici oturum acinca, en yuksek yetki)"
Yaz Gray  "     Betik    : $BASLATICI_KAYNAK  -->  $BASLATICI"
Yaz Gray  "     Eski servis '$SERVIS_ADI' varsa durdurulup silinir"

if ($Kur) {
    Onayla "Baslatici gorevi kaydedilsin, eski '$SERVIS_ADI' servisi (varsa) silinsin mi?"
    Adim "Eski servisi kaldir (varsa)" {
        sc.exe query $SERVIS_ADI 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Yaz Yellow "    Eski servis durduruluyor ve siliniyor..."
            sc.exe stop $SERVIS_ADI 2>&1 | Out-Null
            Start-Sleep -Seconds 2
            sc.exe delete $SERVIS_ADI | Out-Null
        }
    }
    Adim "baslat.ps1 kopyala" {
        if (-not (Test-Path $BASLATICI_KAYNAK)) { throw "baslat.ps1 yok: $BASLATICI_KAYNAK" }
        Copy-Item -Path $BASLATICI_KAYNAK -Destination $BASLATICI -Force
    }
    Adim "Register-ScheduledTask $GOREV_ADI" {
        $eylem = New-ScheduledTaskAction -Execute 'powershell.exe' `
            -Argument "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$BASLATICI`"" `
            -WorkingDirectory $KURULUM_KOK
        $tetik = New-ScheduledTaskTrigger -AtLogOn -User $kullanici
        $kimlik = New-ScheduledTaskPrincipal -UserId $kullanici -LogonType Interactive -RunLevel Highest
        $ayar = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) `
            -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) `
            -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
        Register-ScheduledTask -TaskName $GOREV_ADI -Action $eylem -Trigger $tetik `
            -Principal $kimlik -Settings $ayar -Force | Out-Null
    }
} else {
    Adim "Eski servisi kaldir + baslat.ps1 kopyala + Register-ScheduledTask $GOREV_ADI (AtLogOn)" {}
}

# ── 6. Ozet ───────────────────────────────────────────────────────────────────
Yaz White ""
if ($Kur) {
    Yaz Green "═══ KURULUM TAMAMLANDI ═══"
    Yaz Green "  Simdi baslat   : Start-ScheduledTask -TaskName $GOREV_ADI"
    Yaz Green "  Gorev durumu   : Get-ScheduledTask -TaskName $GOREV_ADI"
    Yaz Green "  Baslatici log  : $LOG_DIZIN\baslat.log"
    Yaz Green "  Dogrula        : http://localhost:$HTTP_PORT/api/v1/version  (200)"
    Yaz Yellow "  Unutma: app.ini icerisindeki SECRET_KEY degerini degistir."
} else {
    Yaz Magenta "═══ KURU CALISTIRMA TAMAMLANDI ═══"
    Yaz Magenta "  Yukaridaki adimlar gercek kurulumda yapilacak."
    Yaz Magenta "  Gercek kurulum icin: .\kur.ps1 -Kur"
}
