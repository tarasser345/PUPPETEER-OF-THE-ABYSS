# Build the Windows player from the command line. ASCII only (PS 5.1).
# Usage: powershell -ExecutionPolicy Bypass -File Tools\build_windows.ps1

param(
    [string]$ProjectPath = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path,
    [string]$UnityExe = ""
)

$ErrorActionPreference = 'Stop'

if (-not $UnityExe) {
    # Сначала — точная версия из ProjectVersion.txt (не самая новая в Hub: API/пакеты могут не совпасть).
    $wanted = ''
    $versionFile = Join-Path $ProjectPath 'ProjectSettings\ProjectVersion.txt'
    if (Test-Path $versionFile) {
        $m = Select-String -Path $versionFile -Pattern 'm_EditorVersion:\s*(\S+)' | Select-Object -First 1
        if ($m) { $wanted = $m.Matches[0].Groups[1].Value }
    }

    if ($wanted) {
        $exact = "C:\Program Files\Unity\Hub\Editor\$wanted\Editor\Unity.exe"
        if (Test-Path $exact) { $UnityExe = $exact }
    }

    if (-not $UnityExe) {
        $roots = @('C:\Program Files\Unity\Hub\Editor')
        foreach ($root in $roots) {
            if (-not (Test-Path $root)) { continue }
            $candidate = Get-ChildItem $root -Directory -ErrorAction SilentlyContinue |
                Sort-Object Name -Descending |
                ForEach-Object { Join-Path $_.FullName 'Editor\Unity.exe' } |
                Where-Object { Test-Path $_ } |
                Select-Object -First 1
            if ($candidate) { $UnityExe = $candidate; break }
        }
    }
}

if (-not $UnityExe -or -not (Test-Path $UnityExe)) {
    Write-Host "[build] Unity Editor not found."
    exit 2
}

$log = Join-Path $ProjectPath 'Tools\unity_build.log'
if (Test-Path $log) { Remove-Item $log -Force }

$unityArgs = @(
    '-batchmode',
    '-nographics',
    '-quit',
    '-projectPath', "`"$ProjectPath`"",
    '-executeMethod', 'Puppeteers.EditorTools.BuildGame.BuildWindows',
    '-logFile', "`"$log`""
)

Write-Host "[build] Unity: $UnityExe"
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$proc = Start-Process -FilePath $UnityExe -ArgumentList $unityArgs -Wait -PassThru -NoNewWindow
$sw.Stop()

$exe = Join-Path $ProjectPath 'Builds\Windows\PuppeteersOfTheAbyss.exe'
Write-Host ("[build] finished in {0:0}s, exit code {1}" -f $sw.Elapsed.TotalSeconds, $proc.ExitCode)

if (Test-Path $exe) {
    $mb = [math]::Round((Get-Item $exe).Length / 1MB, 1)
    Write-Host ("[build] EXE: {0} ({1} MB)" -f $exe, $mb)
    Write-Host 'VERDICT: build created. Double-click the exe.'
    exit 0
}

Write-Host 'VERDICT: no exe. See Tools\unity_build.log'
$lines = Select-String -Path $log -Pattern 'error|Error|BuildFailed' -ErrorAction SilentlyContinue
$lines | Select-Object -First 10 | ForEach-Object { Write-Host ("  " + $_.Line.Trim()) }
exit 1
