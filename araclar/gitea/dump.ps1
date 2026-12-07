<#
.SYNOPSIS
    Gunluk "gitea dump" yedegi ve Gorev Zamanlayici kaydi.
.DESCRIPTION
    Parametresiz mod KURUdur (dry-run): hicbir sey degistirilmez, yalniz gosterilir.
    Gitea calisirken data\queues altindaki LOCK dosyasi kilitlidir ve dump duser (EKO-GIT-23): yedek suresince
    Gitea durdurulur, sonuc ne olursa olsun yeniden baslatilir. Zaten kapaliysa kapali birakilir.
    Eski yedekler OTOMATIK SILINMEZ; disk azalinca uyari yazilir, silme kisinin isidir.
    Drive'a yalniz C:\VAREZ_BACKUPS\gitea\ altindaki bitmis zip dosyalari kopyalanir;
    canli .git ve veri klasoru ve .gecici alt klasoru esitlenmez.
    Zip icinde app.ini (SECRET_KEY) ve veritabani vardir: gizli dosya gibi davran.
    Gorev SYSTEM degil, kuran kisinin oturumunda en yuksek yetkiyle kosar (EKO-GIT-19): SYSTEM altinda
    gitea.exe Uygulama Denetimi'ne takiliyor (CodeIntegrity 3077, servis 4551; EKO-GIT-16). Guvenlik ayari
    degistirilmez. Sifre saklanmaz; gorev yalniz kisi oturum acikken kosar, kacan saat oturum acilinca kosar.
.PARAMETER Kur
    Gunluk gorevi kaydeder (yonetici gerekir, onay ister). Kuran kisinin oturumunda yukseltilmis kosar.
.PARAMETER Kaldir
    Gorevi siler; yedeklere dokunmaz. -Kur olmadan yalniz gosterir.
.PARAMETER Calistir
    Yedegi simdi alir (Gorev Zamanlayici bunu cagirir).
.PARAMETER KurulumKok
    Gitea kurulum klasoru; verilmezse .yolharitasi.toml [eko] gitea_klasor. Gorev kaydi bu degeri
    arguman olarak tasir: yukseltilmis kopya ayar dosyasi okumaz.
#>

param(
    [switch]$Kur,
    [switch]$Kaldir,
    [switch]$Calistir,
    [string]$KurulumKok,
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
        if ($Kur -or $Calistir) { throw "Ayar yok: $anahtar (.yolharitasi.toml [eko] ya da betik parametresi)" }
        return "<$anahtar>"
    }
    if ($deger -cnotmatch $desen -or $deger -eq '0.0.0.0') { throw "Gecersiz ayar: $anahtar = $deger" }
    return $deger
}

if (-not $AyarYolu) { $AyarYolu = Join-Path $PSScriptRoot '..\..\.yolharitasi.toml' }
# kur.ps1 ile ayni desen: surucu koku ve 'gitea' gecmeyen klasor kabul edilmez.
$KLASOR_DESENI = '^[A-Za-z]:(\\[A-Za-z0-9_-][A-Za-z0-9 _.-]*)*\\[A-Za-z0-9_-]*[Gg][Ii][Tt][Ee][Aa][A-Za-z0-9_-]*$'

# -- Sabitler (yollar kur.ps1 ile ayni) ----------------------------------------
# Gorevi kaldirmak klasor istemez; yedek alma ve kurulum klasor yoksa durur.
$KURULUM_KOK = if ($Kaldir) { '' } else { Eko-Deger $KurulumKok 'gitea_klasor' $KLASOR_DESENI }
$EXE         = "$KURULUM_KOK\gitea.exe"
$CONF        = "$KURULUM_KOK\custom\conf\app.ini"
$GOREV_BETIK = "$KURULUM_KOK\dump.ps1"
$YEDEK_KOK   = 'C:\VAREZ_BACKUPS\gitea'
$GECICI      = "$YEDEK_KOK\.gecici"
$GUNLUK      = "$YEDEK_KOK\dump.log"
$GOREV_ADI   = 'Gitea-Gunluk-Dump'
$SUNUCU_GOREV = 'gitea-baslat'
$kullanici   = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$SAAT        = '03:30'
$UYARI_GB    = 20
# ------------------------------------------------------------------------------

function Yaz { param($renk, $mesaj) Write-Host $mesaj -ForegroundColor $renk }

function Onayla {
    param([string]$soru)
    $yanit = Read-Host "`n$soru [e/h]"
    if ($yanit -notmatch '^[eE]') { throw "Kullanici iptali." }
}

function Kaydet {
    param([string]$mesaj)
    $satir = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $mesaj"
    Write-Host $satir
    Add-Content -Path $GUNLUK -Value $satir -Encoding UTF8
}

function DiskUyarisi {
    $surucu = New-Object System.IO.DriveInfo ([System.IO.Path]::GetPathRoot($YEDEK_KOK))
    $bos = [math]::Round($surucu.AvailableFreeSpace / 1GB, 1)
    if ($bos -lt $UYARI_GB) {
        Kaydet "UYARI: diskte $bos GB bos (esik $UYARI_GB GB). Eski yedekleri elle ayikla."
        Write-Warning "Gitea yedek diski doluyor: $bos GB bos."
    }
}

function YoneticiSart {
    $kimlik = [Security.Principal.WindowsIdentity]::GetCurrent()
    $rol = [Security.Principal.WindowsPrincipal]$kimlik
    if (-not $rol.IsInRole([Security.Principal.WindowsBuiltinRole]::Administrator)) {
        throw "Yonetici ayricaligi gerekli."
    }
}

# -- Yedek al ------------------------------------------------------------------
if ($Calistir) {
    New-Item -ItemType Directory -Force -Path $GECICI | Out-Null
    DiskUyarisi
    foreach ($yol in @($EXE, $CONF)) {
        if (-not (Test-Path $yol)) { Kaydet "HATA: bulunamadi: $yol"; exit 1 }
    }
    $ad = "gitea-dump-$(Get-Date -Format 'yyyyMMdd-HHmmss').zip"
    $taslak = "$GECICI\$ad"

    $calisan = @(Get-Process -Name gitea -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $EXE })
    try {
        if ($calisan.Count -gt 0) {
            Kaydet "Gitea yedek icin durduruluyor"
            $calisan | Stop-Process -Force -PassThru | Wait-Process -Timeout 30
        }
        # PS 5.1: yerel programin stderr ciktisi 'Stop' kipinde hata sayilir.
        $ErrorActionPreference = 'Continue'
        $cikti = & $EXE dump --config $CONF --work-path $KURULUM_KOK --tempdir $GECICI --type zip --file $taslak 2>&1
        $kod = $LASTEXITCODE
        $ErrorActionPreference = 'Stop'
    } finally {
        if ($calisan.Count -gt 0) {
            # Gorev hala 'Running' iken baslatma istegi yok sayilir (MultipleInstances IgnoreNew).
            for ($i = 0; $i -lt 30 -and (Get-ScheduledTask -TaskName $SUNUCU_GOREV).State -eq 'Running'; $i++) {
                Start-Sleep -Seconds 1
            }
            Start-ScheduledTask -TaskName $SUNUCU_GOREV
            Kaydet "Gitea yeniden baslatildi (gorev: $SUNUCU_GOREV)"
        }
    }

    if ($kod -ne 0) {
        Kaydet "HATA: gitea dump cikis kodu $kod. $($cikti | Select-Object -Last 3)"
        exit 1
    }
    # Yalniz acilabilen zip yedek klasorune tasinir (yarim dosya Drive'a gitmez).
    try {
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $zip = [System.IO.Compression.ZipFile]::OpenRead($taslak)
        $sayi = $zip.Entries.Count
        $zip.Dispose()
        if ($sayi -eq 0) { throw "zip bos" }
    } catch {
        Kaydet "HATA: zip dogrulanamadi: $taslak ($_)"
        exit 1
    }
    Move-Item -Path $taslak -Destination "$YEDEK_KOK\$ad"
    Kaydet "TAMAM: $YEDEK_KOK\$ad ($sayi girdi)"
    DiskUyarisi
    exit 0
}

# -- Gorevi kaldir -------------------------------------------------------------
if ($Kaldir) {
    if (-not $Kur) {
        Yaz Cyan "  [KURU] Gorev silinecek: $GOREV_ADI (gercek: -Kaldir -Kur)"
        exit 0
    }
    YoneticiSart
    Onayla "$GOREV_ADI gorevi silinsin mi? (yedekler kalir)"
    Unregister-ScheduledTask -TaskName $GOREV_ADI -Confirm:$false
    Yaz Green "Gorev silindi."
    exit 0
}

# -- Kur -----------------------------------------------------------------------
if (-not $Kur) {
    Yaz Magenta "=== KURU CALISTIRMA (dry-run) ==="
    Yaz Cyan "  [KURU] Yedek klasoru : $YEDEK_KOK"
    Yaz Cyan "  [KURU] Betik kopyasi : $GOREV_BETIK"
    Yaz Cyan "  [KURU] Gorev         : $GOREV_ADI, her gun $SAAT, $kullanici oturumunda en yuksek yetki"
    Yaz Cyan "  [KURU] Neden SYSTEM degil: gitea.exe SYSTEM altinda Uygulama Denetimi'ne takiliyor (4551)"
    Yaz Cyan "  [KURU] Disk uyarisi  : bos alan $UYARI_GB GB altinda; otomatik silme yok"
    Yaz Magenta "  Gercek kurulum icin: .\dump.ps1 -Kur"
    exit 0
}

YoneticiSart
if (-not (Test-Path $EXE)) { throw "Once Gitea kurulmali: $EXE" }

Onayla "$YEDEK_KOK olusturulsun ve erisimi daraltilsin mi?"
New-Item -ItemType Directory -Force -Path $GECICI | Out-Null
# SID: S-1-5-18 SYSTEM, S-1-5-32-544 Administrators. Kuran kisi yalniz okur; gorev yukseltilmis
# (Highest) kosar, yazma Administrators uyeliginden gelir.
$kisi = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
icacls $YEDEK_KOK /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' "*${kisi}:(OI)(CI)RX" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "icacls basarisiz: $YEDEK_KOK" }

Onayla "$GOREV_ADI gorevi (her gun $SAAT, $kullanici oturumunda yukseltilmis) kaydedilsin mi?"
# Yukseltilmis calisan kopyayi yalniz yonetici degistirebilmeli (S-0096).
Copy-Item -Path $PSCommandPath -Destination $GOREV_BETIK -Force
icacls $GOREV_BETIK /inheritance:r /grant:r '*S-1-5-18:F' '*S-1-5-32-544:F' '*S-1-5-32-545:RX' | Out-Null
if ($LASTEXITCODE -ne 0) { throw "icacls basarisiz: $GOREV_BETIK" }

$eylem = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$GOREV_BETIK`" -Calistir -KurulumKok `"$KURULUM_KOK`"" `
    -WorkingDirectory $KURULUM_KOK
$tetik = New-ScheduledTaskTrigger -Daily -At $SAAT
# EKO-GIT-19: SYSTEM hesabi degil; gitea-baslat gibi kisi oturumu + Highest (kur.ps1 adim 5).
$kimlik = New-ScheduledTaskPrincipal -UserId $kullanici -LogonType Interactive -RunLevel Highest
$ayar = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $GOREV_ADI -Action $eylem -Trigger $tetik `
    -Principal $kimlik -Settings $ayar -Force | Out-Null
Yaz Green "Gorev kaydedildi. Simdi denemek icin: Start-ScheduledTask -TaskName $GOREV_ADI"
Yaz Green "Sonuc: $GUNLUK (TAMAM satiri + $YEDEK_KOK altinda zip)"
Yaz Green "Takilirsa: Get-ScheduledTaskInfo -TaskName $GOREV_ADI (LastTaskResult) ve CodeIntegrity/Operational 3077"
