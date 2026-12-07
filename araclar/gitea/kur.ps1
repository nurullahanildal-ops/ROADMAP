#Requires -RunAsAdministrator
<#
.SYNOPSIS
    Gitea Windows servisi kurulum betiği.
.DESCRIPTION
    Varsayilan mod KURUdur (dry-run): hicbir sey degistirilmez, yalniz gosterilir.
    Gercek kurulum icin: .\kur.ps1 -Kur
.PARAMETER Kur
    Gercek kurulum; her adim icin onay istenir.
#>

param([switch]$Kur)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# ── Sabitler ──────────────────────────────────────────────────────────────────
$GITEA_SURUMU    = '1.22.6'
# SHA256 resmi surum dosyasindan (2026-12-07, kisi onayi K-0347):
#   https://github.com/go-gitea/gitea/releases/download/v1.22.6/gitea-1.22.6-windows-4.0-amd64.exe.sha256
#   (dl.gitea.com/gitea/1.22.6/ ayni dosyayi verir.) Surum degisirse bu deger de degisir.
$GITEA_SHA256    = '8ad9571723ffb703aba7310ce05ada26851b97234aad89d79b4ba8eec7f400ba'
$INDIRME_URL     = "https://dl.gitea.com/gitea/$GITEA_SURUMU/gitea-$GITEA_SURUMU-windows-4.0-amd64.exe"
$KURULUM_KOK     = 'C:\VAREZ-SIRKET\80-SERVIS\gitea'
$EXE             = "$KURULUM_KOK\gitea.exe"
$CONF_DIZIN      = "$KURULUM_KOK\custom\conf"
$CONF            = "$CONF_DIZIN\app.ini"
$VERI_KOK        = "$KURULUM_KOK\veri"
$SQLITE_DB       = "$VERI_KOK\gitea.db"
$DEPO_KOK        = "$VERI_KOK\repos"
$LOG_DIZIN       = "$KURULUM_KOK\log"
$HTTP_PORT       = 3000
$SSH_PORT        = 2222
$SERVIS_ADI      = 'gitea'
$SERVIS_GORUNEN  = 'Gitea — LAN Git servisi'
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
foreach ($d in @($KURULUM_KOK, $CONF_DIZIN, $VERI_KOK, $DEPO_KOK, $LOG_DIZIN)) {
    Yaz Gray "     $d"
    Adim "mkdir $d" { New-Item -ItemType Directory -Force -Path $d | Out-Null }
}

# gitea.exe SYSTEM olarak calisir (servis + gunluk dump gorevi). C:\ altindan miras izinle yonetici olmayan
# kullanici exe'yi degistirip SYSTEM yetkisi alabilir (S-0096). Miras kesilir; yalniz SYSTEM ve Administrators.
# SID: S-1-5-18 SYSTEM, S-1-5-32-544 Administrators.
Yaz White "`n1b. Erisim daraltilacak: $KURULUM_KOK (miras yok; SYSTEM + Administrators tam)"
Adim "icacls $KURULUM_KOK /inheritance:r" {
    icacls $KURULUM_KOK /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "icacls basarisiz: $KURULUM_KOK" }
}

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

# ── 4. app.ini ────────────────────────────────────────────────────────────────
Yaz White "`n4. app.ini yazilacak: $CONF"

$APP_INI = @"
APP_NAME = Gitea -- LAN
RUN_MODE = prod

[server]
HTTP_PORT          = $HTTP_PORT
SSH_PORT           = $SSH_PORT
START_SSH_SERVER   = true
SSH_DOMAIN         = localhost
DOMAIN             = localhost
ROOT_URL           = http://localhost:$HTTP_PORT/
DISABLE_SSH        = false

[database]
DB_TYPE = sqlite3
PATH    = $SQLITE_DB

[repository]
ROOT = $DEPO_KOK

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

Adim "app.ini yaz" {
    Set-Content -Path $CONF -Value $APP_INI -Encoding UTF8
    Yaz Yellow "    UYARI: app.ini icerisindeki SECRET_KEY degerini degistir."
}

# ── 5. sc.exe servisi ─────────────────────────────────────────────────────────
Yaz White "`n5. Windows servisi kaydedilecek:"
Yaz Gray  "     Ad       : $SERVIS_ADI"
Yaz Gray  "     Baslatma : delayed-auto"
Yaz Gray  "     binPath  : `"$EXE web --config $CONF`""

if ($Kur) {
    Onayla "Windows servisi kaydedilsin mi?"
    Adim "Mevcut servisi kaldir (varsa)" {
        $durum = sc.exe query $SERVIS_ADI 2>&1
        if ($LASTEXITCODE -eq 0) {
            Yaz Yellow "    Mevcut servis durduruluyor ve siliniyor..."
            sc.exe stop $SERVIS_ADI 2>&1 | Out-Null
            Start-Sleep -Seconds 2
            sc.exe delete $SERVIS_ADI | Out-Null
            Start-Sleep -Seconds 1
        }
    }
    Adim "sc.exe create" {
        sc.exe create $SERVIS_ADI `
            binPath= "`"$EXE`" web --config `"$CONF`"" `
            start= delayed-auto `
            DisplayName= $SERVIS_GORUNEN
        sc.exe description $SERVIS_ADI $SERVIS_GORUNEN
    }
} else {
    Adim "sc.exe create $SERVIS_ADI ... start= delayed-auto" {}
}

# ── 6. Ozet ───────────────────────────────────────────────────────────────────
Yaz White ""
if ($Kur) {
    Yaz Green "═══ KURULUM TAMAMLANDI ═══"
    Yaz Green "  Servisi baslat : sc.exe start $SERVIS_ADI"
    Yaz Green "  Servis durumu  : sc.exe query $SERVIS_ADI"
    Yaz Green "  Gitea adresi   : http://localhost:$HTTP_PORT/"
    Yaz Yellow "  Unutma: app.ini icerisindeki SECRET_KEY degerini degistir."
} else {
    Yaz Magenta "═══ KURU CALISTIRMA TAMAMLANDI ═══"
    Yaz Magenta "  Yukaridaki adimlar gercek kurulumda yapilacak."
    Yaz Magenta "  Gercek kurulum icin: .\kur.ps1 -Kur"
}
