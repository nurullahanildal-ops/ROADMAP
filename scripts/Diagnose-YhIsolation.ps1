<#
.SYNOPSIS
  Read-only diagnostic for a YH worker machine: hardware, virtualization /
  isolation features and tool chain.

.DESCRIPTION
  SAFETY CONTRACT (read-only):
   - Changes no Windows setting, registry key, service, feature or file.
   - Starts or stops no service, installs nothing, downloads nothing.
   - Runs no agent (Claude Code, OpenCode, Continue CLI are never executed;
     their versions are read from install metadata only).
   - Makes no network / API call.
   - Reads no credential, token, API key, auth file or personal document.
   - Only external programs run: git, python/py, node, ssh with a version
     flag, and nvidia-smi with a query flag (all local, no network).
   - Writes nothing unless -JsonPath is given (then only that one file).

.PARAMETER JsonPath
  Optional. If given, the full result is also written there as JSON.

.EXAMPLE
  powershell -NoProfile -File scripts\Diagnose-YhIsolation.ps1
  powershell -NoProfile -File scripts\Diagnose-YhIsolation.ps1 -JsonPath $env:TEMP\yh-diag.json
#>
[CmdletBinding()]
param(
    [string]$JsonPath
)

$ErrorActionPreference = 'Continue'
$R = [ordered]@{}

function Try-Get([scriptblock]$Block, $Default = $null) {
    try { & $Block } catch { $Default }
}

function GB($bytes) {
    if ($null -eq $bytes -or $bytes -eq 0) { return $null }
    [math]::Round([double]$bytes / 1GB, 1)
}

function Get-RegValue($Path, $Name) {
    Try-Get { (Get-ItemProperty -Path $Path -Name $Name -ErrorAction Stop).$Name }
}

# Runs a local program with a version flag and returns its first output line.
function Get-ExeVersion($Exe, [string[]]$VersionArgs) {
    try {
        $out = & $Exe @VersionArgs 2>&1 | Select-Object -First 1
        if ($out -is [System.Management.Automation.ErrorRecord]) { $out = $out.Exception.Message }
        if ($null -ne $out) { ($out | Out-String).Trim() } else { $null }
    } catch { $null }
}

function Get-Tool($Name) {
    $c = Get-Command $Name -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($c) { $c.Source } else { $null }
}

# Reads only the "version" field of an npm package.json (never other files).
function Get-NpmPkgVersion([string[]]$PkgDirs) {
    $roots = @()
    if ($env:APPDATA) { $roots += (Join-Path $env:APPDATA 'npm\node_modules') }
    if ($env:ProgramFiles) { $roots += (Join-Path $env:ProgramFiles 'nodejs\node_modules') }
    foreach ($root in $roots) {
        foreach ($p in $PkgDirs) {
            $pj = Join-Path (Join-Path $root $p) 'package.json'
            if (Test-Path -LiteralPath $pj) {
                $v = Try-Get { (Get-Content -LiteralPath $pj -Raw -ErrorAction Stop | ConvertFrom-Json).version }
                if ($v) { return [ordered]@{ Package = $p; Version = $v; Root = $root } }
            }
        }
    }
    $null
}

# ---------------------------------------------------------------- Machine
$cs   = Try-Get { Get-CimInstance Win32_ComputerSystem -ErrorAction Stop }
$encl = Try-Get { Get-CimInstance Win32_SystemEnclosure -ErrorAction Stop }
$bat  = @(Try-Get { Get-CimInstance Win32_Battery -ErrorAction Stop })
$R.Machine = [ordered]@{
    Manufacturer       = $cs.Manufacturer
    Model              = $cs.Model
    ChassisTypes       = if ($encl) { ($encl.ChassisTypes -join ',') } else { $null }
    HasBattery         = ($bat.Count -gt 0)
    PCSystemType       = $cs.PCSystemType   # 1 desktop, 2 mobile/laptop
    HypervisorPresent  = $cs.HypervisorPresent
}

# ---------------------------------------------------------------- Windows
$os = Try-Get { Get-CimInstance Win32_OperatingSystem -ErrorAction Stop }
$nt = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$R.Windows = [ordered]@{
    Caption        = $os.Caption
    EditionID      = Get-RegValue $nt 'EditionID'
    DisplayVersion = Get-RegValue $nt 'DisplayVersion'
    Build          = $os.BuildNumber
    UBR            = Get-RegValue $nt 'UBR'
    Architecture   = $os.OSArchitecture
    LastBoot       = if ($os) { $os.LastBootUpTime.ToString('yyyy-MM-dd HH:mm') } else { $null }
}

# ---------------------------------------------------------------- CPU
$cpu = @(Try-Get { Get-CimInstance Win32_Processor -ErrorAction Stop })
$R.CPU = foreach ($c in $cpu) {
    [ordered]@{
        Name                       = ($c.Name -replace '\s+', ' ').Trim()
        Cores                      = $c.NumberOfCores
        LogicalProcessors          = $c.NumberOfLogicalProcessors
        MaxClockMHz                = $c.MaxClockSpeed
        VirtualizationFirmwareOn   = $c.VirtualizationFirmwareEnabled
        VMMonitorModeExtensions    = $c.VMMonitorModeExtensions
        SLAT                       = $c.SecondLevelAddressTranslationExtensions
    }
}

# ---------------------------------------------------------------- RAM
$dimms = @(Try-Get { Get-CimInstance Win32_PhysicalMemory -ErrorAction Stop })
$R.RAM = [ordered]@{
    TotalGB   = GB $cs.TotalPhysicalMemory
    FreeGB    = if ($os) { [math]::Round($os.FreePhysicalMemory / 1MB, 1) } else { $null }
    Modules   = @($dimms | ForEach-Object {
        [ordered]@{ SizeGB = GB $_.Capacity; SpeedMHz = $_.ConfiguredClockSpeed; Slot = $_.DeviceLocator }
    })
}

# ---------------------------------------------------------------- GPU / VRAM
# Win32_VideoController.AdapterRAM is capped at 4 GB, so the display class
# registry key (qwMemorySize) is read as the more accurate VRAM source.
$gpuReg = @{}
$classKey = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
Get-ChildItem -Path $classKey -ErrorAction SilentlyContinue | Where-Object { $_.PSChildName -match '^\d{4}$' } | ForEach-Object {
    $p = Try-Get { Get-ItemProperty -Path $_.PSPath -ErrorAction Stop }
    if ($p -and $p.DriverDesc) {
        $q = $p.'HardwareInformation.qwMemorySize'
        if ($q) { $gpuReg[$p.DriverDesc] = [double]$q }
    }
}
$vc = @(Try-Get { Get-CimInstance Win32_VideoController -ErrorAction Stop })
$R.GPU = foreach ($g in $vc) {
    $vram = if ($gpuReg.ContainsKey($g.Name)) { $gpuReg[$g.Name] } else { $g.AdapterRAM }
    [ordered]@{
        Name          = $g.Name
        VRAM_GB       = GB $vram
        DriverVersion = $g.DriverVersion
    }
}
$nvsmi = Get-Tool 'nvidia-smi'
$R.NvidiaSmi = if ($nvsmi) {
    Try-Get { (& $nvsmi --query-gpu=name,memory.total,driver_version --format=csv,noheader 2>&1 | Out-String).Trim() }
} else { 'not found' }

# ---------------------------------------------------------------- Disk
$pd = @(Try-Get { Get-PhysicalDisk -ErrorAction Stop })
$R.PhysicalDisks = @($pd | ForEach-Object {
    [ordered]@{ Name = $_.FriendlyName; MediaType = "$($_.MediaType)"; BusType = "$($_.BusType)"; SizeGB = GB $_.Size; Health = "$($_.HealthStatus)" }
})
$ld = @(Try-Get { Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' -ErrorAction Stop })
$R.Volumes = @($ld | ForEach-Object {
    [ordered]@{ Drive = $_.DeviceID; FileSystem = $_.FileSystem; SizeGB = GB $_.Size; FreeGB = GB $_.FreeSpace }
})

# ---------------------------------------------------------------- BIOS / Secure Boot
$bios = Try-Get { Get-CimInstance Win32_BIOS -ErrorAction Stop }
# Confirm-SecureBootUEFI needs admin; the State key is readable without it.
$sbState = Get-RegValue 'HKLM:\SYSTEM\CurrentControlSet\Control\SecureBoot\State' 'UEFISecureBootEnabled'
$R.Firmware = [ordered]@{
    BIOSVendor        = $bios.Manufacturer
    BIOSVersion       = $bios.SMBIOSBIOSVersion
    BIOSDate          = if ($bios -and $bios.ReleaseDate) { $bios.ReleaseDate.ToString('yyyy-MM-dd') } else { $null }
    FirmwareType      = if ($null -ne $sbState) { 'UEFI' } else { 'Legacy or unknown' }
    SecureBootEnabled = if ($null -eq $sbState) { $null } else { [bool]$sbState }
    VirtualizationInFirmware = if ($cpu.Count) { $cpu[0].VirtualizationFirmwareEnabled } else { $null }
    Note = 'If HypervisorPresent=True, Windows hides the firmware flag (reports False); virtualization is then on.'
}

# ---------------------------------------------------------------- VBS / Device Guard
$dg = Try-Get { Get-CimInstance -Namespace root\Microsoft\Windows\DeviceGuard -ClassName Win32_DeviceGuard -ErrorAction Stop }
$vbsMap = @{ 0 = 'Off'; 1 = 'Enabled, not running'; 2 = 'Running' }
$svcMap = @{ 1 = 'Credential Guard'; 2 = 'HVCI (Memory integrity)'; 3 = 'System Guard'; 4 = 'SMM protection'; 7 = 'Kernel-mode HW stack protection' }
$R.VBS = if ($dg) {
    [ordered]@{
        Status              = $vbsMap[[int]$dg.VirtualizationBasedSecurityStatus]
        ServicesRunning     = (@($dg.SecurityServicesRunning | Where-Object { $_ -ne 0 } | ForEach-Object { if ($svcMap.ContainsKey([int]$_)) { $svcMap[[int]$_] } else { "id $_" } }) -join ', ')
        ServicesConfigured  = (@($dg.SecurityServicesConfigured | Where-Object { $_ -ne 0 } | ForEach-Object { if ($svcMap.ContainsKey([int]$_)) { $svcMap[[int]$_] } else { "id $_" } }) -join ', ')
    }
} else { 'unavailable' }

# ---------------------------------------------------------------- Optional features
# Win32_OptionalFeature is readable without admin. InstallState: 1 Enabled, 2 Disabled, 3 Absent.
$featNames = @(
    'Microsoft-Hyper-V-All', 'Microsoft-Hyper-V', 'Microsoft-Hyper-V-Hypervisor',
    'Microsoft-Hyper-V-Management-PowerShell',
    'Containers-DisposableClientVM',   # Windows Sandbox
    'VirtualMachinePlatform', 'HypervisorPlatform',
    'Microsoft-Windows-Subsystem-Linux', 'Containers'
)
$stateMap = @{ 1 = 'Enabled'; 2 = 'Disabled'; 3 = 'Absent (not offered on this edition)'; 4 = 'Unknown' }
$allFeat = @(Try-Get { Get-CimInstance Win32_OptionalFeature -ErrorAction Stop })
$R.OptionalFeatures = [ordered]@{}
foreach ($f in $featNames) {
    $hit = $allFeat | Where-Object { $_.Name -eq $f } | Select-Object -First 1
    $R.OptionalFeatures[$f] = if ($hit) { $stateMap[[int]$hit.InstallState] } else { 'Not present' }
}

# ---------------------------------------------------------------- Services (status only, never started)
$svcNames = 'vmms', 'vmcompute', 'HvHost', 'CmService', 'LxssManager', 'WslService', 'Tailscale', 'sshd', 'ssh-agent'
$R.Services = [ordered]@{}
foreach ($s in $svcNames) {
    $svc = Get-Service -Name $s -ErrorAction SilentlyContinue
    $R.Services[$s] = if ($svc) { "$($svc.Status) / $($svc.StartType)" } else { 'not installed' }
}

# ---------------------------------------------------------------- Virtual network
$nics = @(Try-Get { Get-NetAdapter -IncludeHidden -ErrorAction Stop })
$virt = $nics | Where-Object {
    $_.InterfaceDescription -match 'Hyper-V|Virtual|vEthernet|WSL|Tailscale|Wintun|TAP|VMware|VirtualBox' -or $_.Name -match 'vEthernet|Tailscale'
}
$R.VirtualNetwork = [ordered]@{
    Adapters = @($virt | ForEach-Object {
        [ordered]@{ Name = $_.Name; Description = $_.InterfaceDescription; Status = "$($_.Status)" }
    })
    HyperVSwitchExtensionDriver = if (Get-Service -Name 'VMSMP' -ErrorAction SilentlyContinue) { 'present' } else { 'absent' }
}

# ---------------------------------------------------------------- Tools
$T = [ordered]@{}

$git = Get-Tool 'git'
$T.Git = [ordered]@{ Path = $git; Version = if ($git) { Get-ExeVersion $git @('--version') } else { $null } }

$py = Get-Tool 'py'
$python = Get-Tool 'python'
$T.Python = [ordered]@{
    PyLauncher = $py
    Installs   = if ($py) { Try-Get { (& $py -0p 2>&1 | Out-String).Trim() } } else { $null }
    PythonOnPath = $python
    PythonOnPathVersion = if ($python -and $python -notmatch 'WindowsApps') { Get-ExeVersion $python @('--version') } elseif ($python) { 'Microsoft Store alias (not run)' } else { $null }
}

$node = Get-Tool 'node'
$T.Node = [ordered]@{ Path = $node; Version = if ($node) { Get-ExeVersion $node @('--version') } else { $null } }

# Claude Code: not executed. Native install keeps versions as folder names.
$claude = Get-Tool 'claude'
$claudeVers = $null
$nativeDir = Join-Path $env:USERPROFILE '.local\share\claude\versions'
if (Test-Path -LiteralPath $nativeDir) {
    $claudeVers = (@(Get-ChildItem -LiteralPath $nativeDir -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 3 -ExpandProperty Name) -join ', ')
}
$T.ClaudeCode = [ordered]@{
    Path           = $claude
    NativeVersions = $claudeVers
    NpmPackage     = Get-NpmPkgVersion @('@anthropic-ai\claude-code')
    FileVersion    = if ($claude) { Try-Get { (Get-Item -LiteralPath $claude -ErrorAction Stop).VersionInfo.ProductVersion } } else { $null }
}

$oc = Get-Tool 'opencode'
$T.OpenCode = [ordered]@{
    Path       = $oc
    NpmPackage = Get-NpmPkgVersion @('opencode-ai')
}

$cn = Get-Tool 'cn'
$T.ContinueCLI = [ordered]@{
    Path       = $cn
    NpmPackage = Get-NpmPkgVersion @('@continuedev\cli')
}

$ts = Get-Tool 'tailscale'
if (-not $ts -and $env:ProgramFiles) {
    $cand = Join-Path $env:ProgramFiles 'Tailscale\tailscale.exe'
    if (Test-Path -LiteralPath $cand) { $ts = $cand }
}
$T.Tailscale = [ordered]@{
    Path        = $ts
    FileVersion = if ($ts) { Try-Get { (Get-Item -LiteralPath $ts -ErrorAction Stop).VersionInfo.ProductVersion } } else { $null }
    Service     = $R.Services['Tailscale']
}

$ssh = Get-Tool 'ssh'
$winSsh = $null
if ($env:SystemRoot) {
    $cand = Join-Path $env:SystemRoot 'System32\OpenSSH\ssh.exe'
    if (Test-Path -LiteralPath $cand) { $winSsh = $cand }
}
$T.OpenSSH = [ordered]@{
    ClientPath    = $ssh
    ClientVersion = if ($ssh) { Get-ExeVersion $ssh @('-V') } else { $null }
    WindowsClientPath    = $winSsh
    WindowsClientVersion = if ($winSsh) { Get-ExeVersion $winSsh @('-V') } else { $null }
    ServerService = $R.Services['sshd']
    AgentService  = $R.Services['ssh-agent']
}
$R.Tools = $T

# ---------------------------------------------------------------- Context
$R.Context = [ordered]@{
    ComputerName = $env:COMPUTERNAME
    IsAdmin      = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    PowerShell   = $PSVersionTable.PSVersion.ToString()
    TakenAt      = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
}

# ---------------------------------------------------------------- Output
$json = $R | ConvertTo-Json -Depth 6
if ($JsonPath) {
    $json | Out-File -LiteralPath $JsonPath -Encoding utf8
    Write-Host "JSON written: $JsonPath"
}
$json
