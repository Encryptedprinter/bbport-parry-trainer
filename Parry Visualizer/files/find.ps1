# SPDX-License-Identifier: GPL-2.0-or-later
# Parry Visualizer for bbport: looks for the bbport folder, for Install.cmd / Uninstall.cmd. Writes "number|folder" lines to $Out.
# Only folder names are looked at. Nothing is opened, changed or sent.
param([string]$Out, [double]$Seconds = 20)
$skip = 'windows','windows.old','programdata','appdata','$recycle.bin','system volume information','recovery','perflogs','msocache','winsxs','node_modules','.git','__pycache__','dvdroot_ps4','sce_sys'
$found = New-Object System.Collections.Generic.List[string]
$seen = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
$waiting = New-Object System.Collections.Queue
function Test-Bbport($f) { [IO.File]::Exists("$f\Bloodborne.exe") -and [IO.File]::Exists("$f\run.py") }
# a bbport that is open right now comes first
if (-not $env:PT_SEARCH) {
    foreach ($p in Get-Process -Name Bloodborne, bb-probe -ErrorAction SilentlyContinue) {
        $f = if ($p.Path) { [IO.Path]::GetDirectoryName($p.Path) }
        foreach ($g in $f, $(if ($f) { [IO.Path]::GetDirectoryName($f) })) { if ($g -and (Test-Bbport $g) -and $seen.Add($g)) { $found.Add($g) } }
    }
}
if (Test-Path Env:PT_SEARCH) { $top = $env:PT_SEARCH -split '\|' | Where-Object { $_ } }      # for the tests
else {
    $top = foreach ($h in $env:USERPROFILE, "$env:USERPROFILE\OneDrive") { foreach ($n in 'Desktop','Downloads','Documents') { "$h\$n" } }
    $top += [IO.DriveInfo]::GetDrives() | Where-Object { $_.DriveType -eq 'Fixed' -and $_.IsReady } | ForEach-Object { $_.Name }
}
foreach ($t in $top) { if ([IO.Directory]::Exists($t)) { $waiting.Enqueue(@($t, 0)) } }
$clock = [Diagnostics.Stopwatch]::StartNew()
if ($found.Count) { $Seconds = 4 }
while ($waiting.Count -and $found.Count -lt 9 -and $clock.Elapsed.TotalSeconds -lt $Seconds) {
    $f, $depth = $waiting.Dequeue()
    if (-not $seen.Add($f)) { continue }
    if (Test-Bbport $f) { $found.Add($f); $Seconds = [Math]::Min($Seconds, $clock.Elapsed.TotalSeconds + 4); continue }
    if ($depth -ge 4) { continue }
    try {
        foreach ($d in (New-Object IO.DirectoryInfo $f).EnumerateDirectories()) {
            if ($skip -notcontains $d.Name -and -not ($d.Attributes -band [IO.FileAttributes]::ReparsePoint)) { $waiting.Enqueue(@($d.FullName, ($depth + 1))) }
        }
    } catch { }
}
$n = 0
$lines = foreach ($f in $found) { $n++; "$n|$f" }
[IO.File]::WriteAllLines($Out, [string[]]@($lines), [Text.Encoding]::GetEncoding([Globalization.CultureInfo]::CurrentCulture.TextInfo.OEMCodePage))
