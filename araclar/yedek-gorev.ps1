# Yedek için Windows zamanlanmış görevleri (P28). HAZIRDIR, KENDİLİĞİNDEN KURULMAZ: kişi kendi terminalinde çalıştırır.
#
#   powershell -ExecutionPolicy Bypass -File araclar\yedek-gorev.ps1 -Kok C:\Projeler\proje            # önce ne yapacağını yazar
#   powershell -ExecutionPolicy Bypass -File araclar\yedek-gorev.ps1 -Kok C:\Projeler\proje -Kur       # görevleri kurar
#   powershell -ExecutionPolicy Bypass -File araclar\yedek-gorev.ps1 -Kok C:\Projeler\proje -Kaldir    # görevleri siler
#
# İki görev: her gün 02:47'de `yedek.py al`, her pazar 03:23'te `yedek.py dene` (sonuç .yolharitasi\onbellek\yedek_deneme.json).
# Hedefler projenin .yolharitasi.toml dosyasında: [yedek] hedefler = ["D:/Yedek", "\\\\nas\\yedek"].

param(
    [Parameter(Mandatory = $true)][string]$Kok,
    [switch]$Kur,
    [switch]$Kaldir,
    [string]$Python = "py -3.12"
)

$ErrorActionPreference = "Stop"
$Betik = Join-Path $PSScriptRoot "yedek.py"
$Ad = Split-Path -Leaf $Kok
$Gorevler = @(
    @{ Ad = "yh-yedek-al-$Ad";   Eylem = "al";   Zaman = @("/SC", "DAILY", "/ST", "02:47") },
    @{ Ad = "yh-yedek-dene-$Ad"; Eylem = "dene"; Zaman = @("/SC", "WEEKLY", "/D", "SUN", "/ST", "03:23") }
)

foreach ($g in $Gorevler) {
    $Komut = "$Python `"$Betik`" $($g.Eylem) --kok `"$Kok`""
    if ($Kaldir) {
        Write-Host "siliniyor: $($g.Ad)"
        schtasks /Delete /TN $g.Ad /F | Out-Null
    } elseif ($Kur) {
        Write-Host "kuruluyor: $($g.Ad) -> $Komut"
        schtasks /Create /TN $g.Ad /TR $Komut @($g.Zaman) /F | Out-Null
    } else {
        Write-Host "kurulacak (yalnız gösterim, -Kur ile kurulur): $($g.Ad) $($g.Zaman -join ' ') -> $Komut"
    }
}
