<#
.SYNOPSIS
    Gitea baslatici: oturum acilisinda zamanlanmis gorevle calisir (EKO-GIT-16).
.DESCRIPTION
    Windows servisi olarak SYSTEM altinda gitea.exe Uygulama Denetimi'ne takiliyor (sc.exe start 4551).
    Ayni exe kisinin yonetici oturumunda calisiyor; guvenlik ayari degistirilmez, gitea bu yoldan baslatilir.
    kur.ps1 bu dosyayi korunan kurulum kokune kopyalar ve "gitea-baslat" gorevini kaydeder.
    Adimlar: PATH'e Git bash'i ekle (SCRIPT_TYPE uyarisi), veritabani yoksa migrate, zaten calisiyorsa cik, web.
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$KOK       = $PSScriptRoot
$EXE       = Join-Path $KOK 'gitea.exe'
$CONF      = Join-Path $KOK 'custom\conf\app.ini'
$SQLITE_DB = Join-Path $KOK 'veri\gitea.db'
$LOG_DIZIN = Join-Path $KOK 'log'
$GUNLUK    = Join-Path $LOG_DIZIN 'baslat.log'

function Gunluk {
    param([string]$mesaj)
    $satir = '{0}  {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $mesaj
    Add-Content -Path $GUNLUK -Value $satir -Encoding UTF8
}

New-Item -ItemType Directory -Force -Path $LOG_DIZIN | Out-Null

try {
    if (-not (Test-Path $EXE))  { throw "gitea.exe yok: $EXE" }
    if (-not (Test-Path $CONF)) { throw "app.ini yok: $CONF" }

    # Tek ornek: ayni exe calisiyorsa (elle acilmis ya da gorev iki kez tetiklenmis) dokunma.
    $calisan = Get-Process -Name gitea -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -eq $EXE }
    if ($calisan) {
        Gunluk "zaten calisiyor (PID $($calisan[0].Id)); cikiliyor"
        exit 0
    }

    # Git bash PATH'te yoksa Gitea SCRIPT_TYPE=bash uyarisi verir ve depo kancalari calismaz.
    $adaylar = @(Join-Path $env:ProgramFiles 'Git\bin')
    $git = Get-Command git.exe -ErrorAction SilentlyContinue
    if ($git) { $adaylar += Join-Path (Split-Path (Split-Path $git.Source)) 'bin' }
    $gitBin = $adaylar | Where-Object { Test-Path (Join-Path $_ 'bash.exe') } | Select-Object -First 1
    if ($gitBin) {
        if (($env:PATH -split ';') -notcontains $gitBin) { $env:PATH = "$gitBin;$env:PATH" }
        Gunluk "PATH'e eklendi: $gitBin"
    } else {
        Gunluk "UYARI: Git bash.exe bulunamadi; SCRIPT_TYPE uyarisi surer"
    }

    # Ilk kurulum: veritabani yoksa tablolar olusturulur.
    if (-not (Test-Path $SQLITE_DB)) {
        Gunluk "veritabani yok, gitea migrate"
        & $EXE migrate --config $CONF
        if ($LASTEXITCODE -ne 0) { throw "gitea migrate basarisiz (cikis $LASTEXITCODE)" }
    }

    Gunluk "gitea web basliyor"
    # Gorev, gitea calistikca acik kalir; cikinca cikis kodu gorevin yeniden deneme ayarina gider.
    $surec = Start-Process -FilePath $EXE -ArgumentList @('web', '--config', "`"$CONF`"") `
        -WorkingDirectory $KOK -NoNewWindow -PassThru -Wait `
        -RedirectStandardOutput (Join-Path $LOG_DIZIN 'baslat-cikti.log') `
        -RedirectStandardError (Join-Path $LOG_DIZIN 'baslat-hata.log')
    Gunluk "gitea web cikti (cikis $($surec.ExitCode))"
    exit $surec.ExitCode
} catch {
    Gunluk "HATA: $($_.Exception.Message)"
    exit 1
}
