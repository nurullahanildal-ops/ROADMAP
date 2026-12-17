# Read-only Windows isolation inventory for the YH desktop/laptop pair.
# No feature changes, service starts, installations, credentials, or user-file scans.
[CmdletBinding()]
param()

$ErrorActionPreference = 'SilentlyContinue'

function Format-State([object]$Value) {
    if ($null -eq $Value) { return 'unknown / unavailable' }
    switch ([int]$Value) {
        1 { return 'Enabled' }
        2 { return 'Disabled' }
        3 { return 'Absent' }
        4 { return 'Unknown' }
        default { return "Unknown ($Value)" }
    }
}

function Safe-Path([string]$Path) {
    if ([string]::IsNullOrWhiteSpace($Path)) { return 'not found' }
    $profile = [Environment]::GetFolderPath('UserProfile')
    if ($profile -and $Path.StartsWith($profile, [StringComparison]::OrdinalIgnoreCase)) {
        return '~' + $Path.Substring($profile.Length)
    }
    return $Path
}

function Find-Application([string]$Name) {
    $command = Get-Command -Name $Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($command) { return Safe-Path $command.Source }
    return 'not found'
}

function Gib([double]$Bytes) {
    return [math]::Round($Bytes / 1GB, 1)
}

$os = Get-CimInstance Win32_OperatingSystem
$computer = Get-CimInstance Win32_ComputerSystem
$processors = @(Get-CimInstance Win32_Processor)
$registry = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$features = @(Get-CimInstance Win32_OptionalFeature)
$featureNames = @(
    'Microsoft-Hyper-V-All', 'Microsoft-Hyper-V-Hypervisor', 'Microsoft-Hyper-V-Services',
    'Microsoft-Hyper-V-Management-PowerShell', 'Containers-DisposableClientVM',
    'VirtualMachinePlatform', 'HypervisorPlatform', 'Containers'
)
$featureLines = foreach ($name in $featureNames) {
    $feature = $features | Where-Object Name -EQ $name | Select-Object -First 1
    if ($feature) { "  $name : $(Format-State $feature.InstallState)" }
    else { "  $name : unknown / not reported by Win32_OptionalFeature" }
}

$deviceGuard = Get-CimInstance -Namespace 'root\Microsoft\Windows\DeviceGuard' -ClassName Win32_DeviceGuard
$deviceGuardStatus = if ($deviceGuard) { [string]$deviceGuard.VirtualizationBasedSecurityStatus } else { 'unknown' }
$securityRunning = if ($deviceGuard -and $deviceGuard.SecurityServicesRunning) {
    (@($deviceGuard.SecurityServicesRunning) -join ', ')
} else { 'none reported' }

$cpuLines = foreach ($cpu in $processors) {
    "  $($cpu.Name.Trim()) | $($cpu.NumberOfCores) cores / $($cpu.NumberOfLogicalProcessors) logical"
    "    BIOS virtualization: $($cpu.VirtualizationFirmwareEnabled); VM-monitor extension: $($cpu.VMMonitorModeExtensions); SLAT: $($cpu.SecondLevelAddressTranslationExtensions)"
}

$gpuRows = @()
$nvidiaSmi = Get-Command -Name nvidia-smi -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if ($nvidiaSmi) {
    $rawGpu = @(& $nvidiaSmi.Source '--query-gpu=name,memory.total,memory.free' '--format=csv,noheader,nounits' 2>$null)
    foreach ($row in $rawGpu) {
        $parts = @($row -split ',', 3 | ForEach-Object { $_.Trim() })
        if ($parts.Count -eq 3) {
            $gpuRows += "  $($parts[0]) | VRAM total $($parts[1]) MiB | free $($parts[2]) MiB (nvidia-smi)"
        }
    }
}
if ($gpuRows.Count -eq 0) {
    foreach ($gpu in (Get-CimInstance Win32_VideoController)) {
        $reported = if ($gpu.AdapterRAM) { "WMI reports $([math]::Round($gpu.AdapterRAM / 1MB, 0)) MiB; values above 4 GiB may be capped" } else { 'VRAM unknown' }
        $gpuRows += "  $($gpu.Name) | $reported"
    }
}
if ($gpuRows.Count -eq 0) { $gpuRows = @('  unknown / unavailable') }

$diskLines = foreach ($disk in (Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3')) {
    "  $($disk.DeviceID) | $(Gib $disk.FreeSpace) GiB free / $(Gib $disk.Size) GiB total"
}

$serviceLines = foreach ($name in @('vmms', 'hvhost', 'vmcompute')) {
    $service = Get-Service -Name $name -ErrorAction SilentlyContinue
    if ($service) { "  $name : $($service.Status) ($($service.StartType))" }
    else { "  $name : not installed / not reported" }
}

$virtualAdapters = @(Get-NetAdapter -IncludeHidden | Where-Object {
    $_.Name -match 'vEthernet|Hyper-V' -or $_.InterfaceDescription -match 'Hyper-V|Virtual Ethernet'
})
$natCommand = Get-Command Get-NetNat -ErrorAction SilentlyContinue
$natCount = if ($natCommand) { @(Get-NetNat -ErrorAction SilentlyContinue).Count } else { 'cmdlet unavailable' }
$sandboxFeature = $features | Where-Object Name -EQ 'Containers-DisposableClientVM' | Select-Object -First 1
$sandboxExe = Test-Path (Join-Path $env:WINDIR 'System32\WindowsSandbox.exe')
$edition = switch -Regex ($registry.EditionID) {
    'Professional' { 'Pro'; break }
    'Enterprise' { 'Enterprise'; break }
    'Education' { 'Education'; break }
    default { [string]$registry.EditionID }
}
$sandboxEditionSupported = $edition -in @('Pro', 'Enterprise', 'Education')
$sandboxAvailable = $sandboxEditionSupported -and $sandboxFeature -and $sandboxFeature.InstallState -eq 1 -and $sandboxExe

$optionalFeatureCommand = if (Get-Command Get-WindowsOptionalFeature -ErrorAction SilentlyContinue) { 'available' } else { 'unavailable' }
$hyperVCommand = if (Get-Command Get-VM -ErrorAction SilentlyContinue) { 'available' } else { 'unavailable' }
$vSwitchCommand = if (Get-Command Get-VMSwitch -ErrorAction SilentlyContinue) { 'available' } else { 'unavailable' }
$hyperVModule = @(Get-Module -ListAvailable Hyper-V | Select-Object -ExpandProperty Version -Unique)
$dismModule = @(Get-Module -ListAvailable Dism | Select-Object -ExpandProperty Version -Unique)

$toolLines = foreach ($tool in @(
    @{Label='Git'; Name='git'}, @{Label='Python'; Name='python'}, @{Label='Python launcher'; Name='py'},
    @{Label='Node.js'; Name='node'}, @{Label='Claude Code CLI'; Name='claude'},
    @{Label='OpenCode CLI'; Name='opencode'}, @{Label='Continue CLI'; Name='cn'}, @{Label='YH CLI'; Name='yh'}
)) {
    "  $($tool.Label) : $(Find-Application $tool.Name)"
}

Write-Output 'YH WINDOWS ISOLATION DIAGNOSTIC (read-only)'
Write-Output ('Generated UTC: ' + [DateTime]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss'))
Write-Output ''
Write-Output '[Windows]'
Write-Output "  Caption: $($os.Caption)"
Write-Output "  Edition: $edition (EditionID=$($registry.EditionID))"
Write-Output "  ProductName registry value: $($registry.ProductName)"
Write-Output "  Display version: $($registry.DisplayVersion)"
Write-Output "  Version/build/UBR: $($os.Version) / $($registry.CurrentBuild) / $($registry.UBR)"
Write-Output "  Architecture: $($os.OSArchitecture)"
Write-Output ''
Write-Output '[CPU and virtualization]'
$cpuLines | ForEach-Object { Write-Output $_ }
Write-Output "  Hypervisor present: $($computer.HypervisorPresent)"
Write-Output ''
Write-Output '[RAM]'
Write-Output "  Total: $(Gib ($os.TotalVisibleMemorySize * 1KB)) GiB | free: $(Gib ($os.FreePhysicalMemory * 1KB)) GiB"
Write-Output ''
Write-Output '[GPU]'
$gpuRows | ForEach-Object { Write-Output $_ }
Write-Output ''
Write-Output '[Hyper-V and Windows Sandbox]'
Write-Output "  Windows Sandbox edition supported: $sandboxEditionSupported"
Write-Output "  Windows Sandbox feature: $(if ($sandboxFeature) { Format-State $sandboxFeature.InstallState } else { 'unknown / unavailable' })"
Write-Output "  WindowsSandbox.exe present: $sandboxExe"
Write-Output "  Windows Sandbox available: $sandboxAvailable"
Write-Output "  VBS status numeric: $deviceGuardStatus (0=off, 1=configured, 2=running)"
Write-Output "  Device Guard security services running: $securityRunning"
$featureLines | ForEach-Object { Write-Output $_ }
Write-Output '  Services:'
$serviceLines | ForEach-Object { Write-Output $_ }
Write-Output "  Hyper-V PowerShell module versions: $(if ($hyperVModule) { $hyperVModule -join ', ' } else { 'not installed' })"
Write-Output "  DISM PowerShell module versions: $(if ($dismModule) { $dismModule -join ', ' } else { 'not installed' })"
Write-Output "  Optional-feature command: $optionalFeatureCommand"
Write-Output "  Get-VM command: $hyperVCommand"
Write-Output "  Get-VMSwitch command: $vSwitchCommand"
Write-Output ''
Write-Output '[Virtual networking]'
Write-Output "  Hyper-V/vEthernet adapters: $($virtualAdapters.Count)"
Write-Output "  Get-NetNat available: $([bool]$natCommand) | NAT entries: $natCount"
Write-Output ''
Write-Output '[Local disks]'
$diskLines | ForEach-Object { Write-Output $_ }
Write-Output ''
Write-Output '[Installed developer and agent commands]'
$toolLines | ForEach-Object { Write-Output $_ }
Write-Output ''
Write-Output '[PowerShell]'
Write-Output "  Edition/version: $($PSVersionTable.PSEdition) $($PSVersionTable.PSVersion)"
Write-Output '  The script used CIM, registry reads, Get-Command, Get-Service, and optional-feature inventory only.'
Write-Output '  No services, Windows features, packages, credentials, or user files were changed or read.'
