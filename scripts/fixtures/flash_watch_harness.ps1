# Runs scripts/flash_watch.ps1 on invented disks for check_flash_watch.py. The timelines
# arrive as JSON on stdin. Every function that reaches Windows is replaced, and the disk
# commands themselves throw, so no real disk can be read or changed.
$ErrorActionPreference = 'Stop'
$request = [Console]::In.ReadToEnd() | ConvertFrom-Json -AsHashtable

# Everything loaded or replaced here belongs to one call, so the scripts cannot mix.
function Test-Script([string]$Script) {
    . $Script
    $copyReal = ${function:Copy-Firmware}

    foreach ($name in 'Get-Disk', 'Set-Disk', 'Get-Partition', 'Add-PartitionAccessPath') {
        Set-Item "function:$name" { throw 'the check must never reach a disk command' }
    }
    function Start-Sleep { }
    function Say([string]$Message) { $run.said += $Message }
    function Test-TimeLeft { return $run.step -lt $run.timeline.Count }
    function Get-ConnectedDisk {
        $now = $run.timeline[[Math]::Min($run.step, $run.timeline.Count - 1)]
        $run.step++
        if ($now -is [string]) { throw $now }
        return $now
    }
    function Enable-BootDisk($Disk) { $run.onlined += $Disk.Serial; if ($run.onlineProblem) { throw $run.onlineProblem } }
    function Copy-Firmware([string]$Source, [string]$Hash, [string]$Root) {
        $run.writes += @{ file = Split-Path -Leaf $Source; hash = $Hash; root = $Root }
        return $run.copyErrors ? $run.copyErrors[$run.writes.Count - 1] : $null
    }

    foreach ($case in $request.cases) {
        if ($case.kind -eq 'files') {
            try { $f = Get-FirmwareFile $case.lines; @{ files = @{ LEFT = $f.LEFT.Name; RIGHT = $f.RIGHT.Name } } }
            catch { @{ error = $_.Exception.Message } }
        } elseif ($case.kind -eq 'serials') {
            try { @{ serials = Get-SerialMap $case.left $case.right } } catch { @{ error = $_.Exception.Message } }
        } elseif ($case.kind -eq 'copy') { # an ordinary temporary folder stands in for the drive
            @{ error = & $copyReal $case.source $case.hash $case.root }
        } else {
            $run = @{ said = @(); writes = @(); onlined = @(); step = 0; timeline = $case.timeline
                      copyErrors = $case.copyErrors; onlineProblem = $case.onlineProblem }
            $complete = Invoke-FlashWatch $case.serials $case.files 'fw' ([datetime]::MaxValue)
            @{ said = $run.said; writes = $run.writes; onlined = $run.onlined; complete = $complete }
        }
    }
}

$results = @(foreach ($script in $request.scripts) { , @(Test-Script $script) })
[Console]::Out.WriteLine((ConvertTo-Json -InputObject $results -Depth 7 -Compress))
