#Requires -Version 7.0
<#
.SYNOPSIS
Waits for a Glove80 half in its bootloader and copies the matching firmware file to it.

.DESCRIPTION
Windows only. A file is written only when exactly one bootloader disk is connected and its
serial number, its drive label and the file name all name the same half. Anything else is
reported and refused, including a disk that Windows connected without a drive.

.PARAMETER FirmwareDir
Folder with both .uf2 files and SHA256SUMS from one release.

.PARAMETER List
Show the connected bootloader disks and their serial numbers, change nothing, and stop.

.PARAMETER LeftSerial
Serial number of the left half. Give both serials, or neither to read SerialFile.

.PARAMETER RightSerial
Serial number of the right half.

.PARAMETER SerialFile
JSON file with "LEFT" and "RIGHT". Git ignores the default, .flash-serials.json in the
repository root. The repository is public: never commit a serial number.
#>
param(
    [string]$FirmwareDir,
    [switch]$List,
    [string]$LeftSerial,
    [string]$RightSerial,
    [string]$SerialFile = (Join-Path $PSScriptRoot '../.flash-serials.json'),
    [int]$Minutes = 29
)
$ErrorActionPreference = 'Stop'

$Halves = @{
    LEFT  = @{ Label = 'GLV80LHBOOT'; Board = 'glove80_lh' }
    RIGHT = @{ Label = 'GLV80RHBOOT'; Board = 'glove80_rh' }
}

function Say([string]$Message) {
    [Console]::Out.WriteLine("$(Get-Date -Format HH:mm:ss) $Message")
    [Console]::Out.Flush()
}

# --- Decisions: no disk access, so the check can run them on invented disks. ---

function Test-HalfFile([string]$Half, [string]$Name) {
    $other = $Half -eq 'LEFT' ? 'RIGHT' : 'LEFT'
    return $Name -match "$($Halves[$Half].Board)(?![a-z0-9])" -and $Name -notmatch $Halves[$other].Board
}

function Get-SerialMap([string]$Left, [string]$Right) {
    $Left, $Right = $Left.Trim(), $Right.Trim()
    if (-not $Left -or -not $Right) { throw 'both the LEFT and the RIGHT serial number are needed' }
    if ($Left -eq $Right) { throw 'LEFT and RIGHT have the same serial number' }
    return @{ $Left = 'LEFT'; $Right = 'RIGHT' }
}

function Get-FirmwareFile([string[]]$ChecksumLines) {
    $found = foreach ($line in $ChecksumLines) {
        if ($line -match '^([0-9a-f]{64}) [ *]([^\\/:]+\.uf2)$') { @{ Hash = $Matches[1]; Name = $Matches[2] } }
    }
    $files = @{}
    foreach ($half in $Halves.Keys) {
        $match = @($found | Where-Object { Test-HalfFile $half $_.Name })
        if ($match.Count -ne 1) { throw "SHA256SUMS must list exactly one file for the $half half, found $($match.Count)" }
        $files[$half] = $match[0]
    }
    return $files
}

# Returns Action (wait, online, write or refuse) and Lines, the text to show.
# Done, Onlined and Tried hold serials: flashed, already brought online, already copied to.
function Get-FlashDecision($Disks, $Serials, $Files, $Done, $Onlined, $Tried) {
    $Disks = @($Disks)
    $lines = @(foreach ($d in $Disks) {
        if (@($d.Drives).Count -eq 0) {
            $who = $Serials["$($d.Serial)"] ?? 'unknown'
            "NODRIVE disk $($d.Number) ($who half) is connected but has no drive; offline=$($d.Offline) readonly=$($d.ReadOnly)"
        }
    })
    $result = { param($Action, $Text, $Half) @{ Action = $Action; Lines = @($lines) + @($Text | Where-Object { $_ }); Half = $Half; Disk = $disk } }
    $disk = $null
    if ($Disks.Count -eq 0) { return & $result 'wait' }
    if ($Disks.Count -gt 1) { return & $result 'refuse' "REFUSED $($Disks.Count) bootloader disks are connected; leave only one plugged in" }

    $disk = $Disks[0]
    $half = $Serials["$($disk.Serial)"]
    if (-not $half) { return & $result 'refuse' "REFUSED disk $($disk.Number) has a serial number that is not one of the two known halves; run with -List to see it" }
    if ($disk.Bus -ne 'USB' -or $disk.Size -ge 64MB) { return & $result 'refuse' "REFUSED disk $($disk.Number) is not a small USB disk like the bootloader's" }
    if ($Done -contains $disk.Serial) { return & $result 'refuse' "NOTE $half is back in its bootloader after it was flashed; not writing again" }
    if ($Tried -contains $disk.Serial) { return & $result 'refuse' "REFUSED $half already had one copy; reconnect it in its bootloader to try again" }
    $drives = @($disk.Drives)
    if ($drives.Count -eq 0 -or $disk.Offline -or $disk.ReadOnly) {
        if ($Onlined -contains $disk.Serial) { return & $result 'refuse' "REFUSED $half still has no writable drive after the attempt to bring it online" }
        return & $result 'online' $null $half
    }
    if ($drives.Count -gt 1) { return & $result 'refuse' "REFUSED $half disk has $($drives.Count) drives, expected one" }
    if ($drives[0].Label -ne $Halves[$half].Label) { return & $result 'refuse' "REFUSED serial number says $half but the drive is labelled '$($drives[0].Label)'" }
    if (-not (Test-HalfFile $half $Files[$half].Name)) { return & $result 'refuse' "REFUSED file '$($Files[$half].Name)' is not for the $half half" }
    return & $result 'write' $null $half
}

# The bootloader restarts by itself once it has every block, so the drive must leave
# without a copy error. A pulled cable also makes it leave, but breaks the copy.
function Get-CopyResult([string]$CopyError, [bool]$DriveLeft) {
    if (-not $DriveLeft) { return 'FAILED' }
    return $CopyError ? 'UNSURE' : 'FLASHED'
}

# --- Windows access. The check replaces every function in this block. ---

function Test-TimeLeft([datetime]$Deadline) { (Get-Date) -lt $Deadline }

# Disk number behind a drive letter. Asks the volume itself, so it needs no partition table.
function Get-DriveDiskNumber([string]$Letter) {
    if (-not ('FlashWatch.Volume' -as [type])) {
        Add-Type -Namespace FlashWatch -Name Volume -MemberDefinition @'
[DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
static extern Microsoft.Win32.SafeHandles.SafeFileHandle CreateFileW(string name, uint access, uint share, IntPtr security, uint mode, uint flags, IntPtr template);
[DllImport("kernel32.dll", SetLastError = true)]
static extern bool DeviceIoControl(Microsoft.Win32.SafeHandles.SafeFileHandle handle, uint code, IntPtr input, uint inputSize, int[] output, uint outputSize, out uint returned, IntPtr overlapped);
public static int DiskNumber(string letter) {
    using (var handle = CreateFileW(@"\\.\" + letter + ":", 0, 3, IntPtr.Zero, 3, 0, IntPtr.Zero)) {
        var number = new int[3]; uint returned;
        if (handle.IsInvalid || !DeviceIoControl(handle, 0x2D1080, IntPtr.Zero, 0, number, 12, out returned, IntPtr.Zero)) return -1;
        return number[1];
    }
}
'@
    }
    return [FlashWatch.Volume]::DiskNumber($Letter)
}

# Every nRF UF2 disk, with or without a drive, plus any other drive that carries a half's label.
function Get-ConnectedDisk {
    $volumes = @(foreach ($d in [IO.DriveInfo]::GetDrives()) {
        if ($d.DriveType -notin 'Removable', 'Fixed') { continue }
        try { $label = $d.VolumeLabel } catch { continue } # not ready, or gone again
        @{ Root = $d.Name; Label = $label; Disk = Get-DriveDiskNumber $d.Name.Substring(0, 1) }
    })
    $disks = @(Get-Disk | Where-Object Model -match 'nRF UF2' | ForEach-Object {
        $number = [int]$_.Number
        @{
            Number = $number; Serial = "$($_.SerialNumber)".Trim(); Bus = "$($_.BusType)"; Size = $_.Size
            Offline = [bool]$_.IsOffline; ReadOnly = [bool]$_.IsReadOnly; Drives = @($volumes | Where-Object Disk -eq $number)
        }
    })
    $disks
    foreach ($v in $volumes) {
        if ($v.Label -in $Halves.Values.Label -and $v.Disk -notin $disks.Number) {
            @{ Number = $v.Disk; Serial = ''; Bus = ''; Size = 0; Offline = $false; ReadOnly = $false; Drives = @($v) }
        }
    }
}

# Changes only the disk it is given, after matching its serial number again.
function Enable-BootDisk($Disk) {
    $real = Get-Disk | Where-Object { $_.Number -eq $Disk.Number -and $_.Model -match 'nRF UF2' -and "$($_.SerialNumber)".Trim() -eq $Disk.Serial }
    if (-not $real) { return 'the disk left before it could be changed' }
    if ($real.IsReadOnly) { try { Set-Disk -InputObject $real -IsReadOnly $false } catch { "read-only: $($_.Exception.Message)" } }
    if ($real.IsOffline) { try { Set-Disk -InputObject $real -IsOffline $false } catch { "online: $($_.Exception.Message)" } }
    $hasDrive = { @(Get-ConnectedDisk | Where-Object { $_.Serial -eq $Disk.Serial -and $_.Drives.Count }).Count -gt 0 }
    for ($i = 0; $i -lt 10 -and -not (& $hasDrive); $i++) { Start-Sleep -Milliseconds 500 }
    if (-not (& $hasDrive)) {
        try { Get-Partition -Disk $real | Select-Object -First 1 | Add-PartitionAccessPath -AssignDriveLetter }
        catch { "drive letter: $($_.Exception.Message)" }
        Start-Sleep -Seconds 1
    }
}

# Returns the error text, or nothing. The checksum is read again right before the copy.
function Copy-Firmware([string]$Source, [string]$Hash, [string]$Root) {
    try {
        if ((Get-FileHash -Algorithm SHA256 -LiteralPath $Source).Hash -ne $Hash) { return 'checksum mismatch, nothing was copied' }
        [IO.File]::Copy($Source, (Join-Path $Root (Split-Path -Leaf $Source)), $true)
    } catch { return $_.Exception.Message }
}

# --- The watch loop. Returns whether both halves were flashed. ---

function Invoke-FlashWatch($Serials, $Files, [string]$FirmwareDir, [datetime]$Deadline) {
    $done, $onlined, $tried, $shown = @(), @(), @(), ''
    while ($done.Count -lt 2 -and (Test-TimeLeft $Deadline)) {
        try { $disks = @(Get-ConnectedDisk) } catch {
            $text = "ERROR cannot read the disks: $($_.Exception.Message)"
            if ($text -ne $shown) { Say $text; $shown = $text }
            Start-Sleep -Milliseconds 700
            continue
        }
        # A half that left may be tried again when it comes back.
        $onlined = @($onlined | Where-Object { $_ -in $disks.Serial })
        $tried = @($tried | Where-Object { $_ -in $disks.Serial })

        $now = Get-FlashDecision $disks $Serials $Files $done $onlined $tried
        $text = $now.Lines -join "`n"
        if ($text -ne $shown) { $now.Lines | ForEach-Object { Say $_ }; $shown = $text }

        if ($now.Action -eq 'online') {
            $onlined += $now.Disk.Serial
            $problems = @(try { Enable-BootDisk $now.Disk } catch { $_.Exception.Message })
            Say "ONLINE tried to give the $($now.Half) half a writable drive; problems: $($problems ? ($problems -join ' / ') : 'none')"
        } elseif ($now.Action -eq 'write') {
            # Look again after a pause: the cable may have moved to the other half.
            Start-Sleep -Seconds 1
            try { $disks = @(Get-ConnectedDisk) } catch { continue }
            $again = Get-FlashDecision $disks $Serials $Files $done $onlined $tried
            $root = $now.Disk.Drives[0].Root
            if ($again.Action -ne 'write' -or $again.Half -ne $now.Half -or $again.Disk.Drives[0].Root -ne $root) { continue }
            $half, $serial, $file = $now.Half, $now.Disk.Serial, $Files[$now.Half]
            Say "FOUND $half at $root, copying $($file.Name)"
            $tried += $serial
            $copyError = Copy-Firmware (Join-Path $FirmwareDir $file.Name) $file.Hash $root
            $left = $false
            for ($i = 0; $i -lt 60 -and -not $left; $i++) {
                Start-Sleep -Milliseconds 500
                try { $left = $serial -notin @(Get-ConnectedDisk).Serial } catch { $left = $false }
            }
            switch (Get-CopyResult $copyError $left) {
                'FLASHED' { $done += $serial; Say "FLASHED $half, copied without an error and the drive restarted by itself" }
                'UNSURE' { Say "UNSURE $half, the drive left but the copy broke off: $copyError. Not counted; put it in its bootloader again" }
                'FAILED' { Say "FAILED $half, the drive is still there 30 s later; copy error: $($copyError ? $copyError : 'none')" }
            }
        }
        Start-Sleep -Milliseconds 700
    }
    if ($done.Count -eq 2) { Say 'COMPLETE both halves flashed'; return $true }
    Say "TIMEOUT flashed so far: $($done ? (($done | ForEach-Object { $Serials[$_] }) -join ', ') : 'none')"
    return $false
}

if ($MyInvocation.InvocationName -eq '.') { return } # loaded by the check

if (-not $IsWindows) { Say 'ERROR this script needs Windows'; exit 1 }
if ($List) {
    $disks = @(Get-ConnectedDisk)
    foreach ($d in $disks) {
        $drives = @($d.Drives | ForEach-Object { "$($_.Root) $($_.Label)" }) -join ', '
        Say "DISK $($d.Number) serial '$($d.Serial)' drive: $($drives ? $drives : 'none') offline=$($d.Offline) readonly=$($d.ReadOnly)"
    }
    if (-not $disks) { Say 'No bootloader disk is connected' }
    exit 0
}
try {
    if (-not $FirmwareDir) { throw '-FirmwareDir is needed' }
    if (-not $LeftSerial -and -not $RightSerial) {
        if (-not (Test-Path -LiteralPath $SerialFile)) { throw 'no serial numbers: run with -List, then create .flash-serials.json (see README)' }
        $saved = Get-Content -Raw -LiteralPath $SerialFile | ConvertFrom-Json
        $LeftSerial, $RightSerial = $saved.LEFT, $saved.RIGHT
    }
    $serials = Get-SerialMap $LeftSerial $RightSerial
    $files = Get-FirmwareFile (Get-Content -LiteralPath (Join-Path $FirmwareDir 'SHA256SUMS'))
    foreach ($file in $files.Values) {
        if ((Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $FirmwareDir $file.Name)).Hash -ne $file.Hash) { throw "checksum mismatch: $($file.Name)" }
    }
} catch { Say "ERROR $($_.Exception.Message)"; exit 1 }
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole('Administrator')
if (-not $admin) { Say 'NOTE not running as administrator: a disk that Windows keeps offline can be reported but not brought online' }
Say 'READY put one half in its bootloader'
exit ((Invoke-FlashWatch $serials $files $FirmwareDir (Get-Date).AddMinutes($Minutes)) ? 0 : 2)
