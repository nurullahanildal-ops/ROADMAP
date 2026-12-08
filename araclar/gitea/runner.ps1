<#
.SYNOPSIS
    Gitea Actions runner'i (act_runner) kullanici oturumunda arka planda baslatir (EKO-GIT-10).
.DESCRIPTION
    Kurulum 2026-12-09, yoneticisiz: act_runner 0.2.11 (SHA256 resmi .sha256 dosyasiyla dogrulandi)
    %LOCALAPPDATA%\act_runner altinda; depoya "masaustu" adiyla, "windows:host" etiketiyle kayitli (.runner).
    Host kipinde isler bu kullanicinin yetkisiyle kosar; yukseltilmis (yonetici) baslatilmamali.
    Kalici baslatma kisinin elinde: bu betigin kisayolu Baslangic klasorune konabilir
    (shell:startup), ya da oturum acilisinda elle kosulur. Zaten calisiyorsa bir sey yapmaz.
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$KOK = Join-Path $env:LOCALAPPDATA 'act_runner'
$EXE = Join-Path $KOK 'act_runner.exe'

if (-not (Test-Path $EXE)) { throw "act_runner yok: $EXE (EKO-GIT-10 kurulumu)" }
if (-not (Test-Path (Join-Path $KOK '.runner'))) { throw "runner kayitli degil: $KOK\.runner" }
if (Get-Process -Name act_runner -ErrorAction SilentlyContinue) {
    Write-Output 'act_runner zaten calisiyor'
    return
}
Start-Process -FilePath $EXE -ArgumentList 'daemon', '--config', 'config.yaml' -WorkingDirectory $KOK `
    -WindowStyle Hidden -RedirectStandardOutput (Join-Path $KOK 'daemon.out.log') `
    -RedirectStandardError (Join-Path $KOK 'daemon.log')
Write-Output "act_runner baslatildi ($KOK)"
