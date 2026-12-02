# Runtime smoke test: enters Play mode in Unity batchmode, boots the game,
# checks world/player/hearts and applies a test hit. ASCII only (PS 5.1).
# Usage: powershell -ExecutionPolicy Bypass -File Tools\verify_play.ps1

param(
    [string]$ProjectPath = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path,
    [string]$UnityExe = "",
    [int]$TimeoutSeconds = 360
)

$ErrorActionPreference = 'Stop'

function Find-UnityExe([string]$Root) {
    $roots = @('C:\Program Files\Unity\Hub\Editor', 'C:\Program Files\Unity', 'D:\Unity\Hub\Editor', 'E:\Unity\Hub\Editor')

    $wanted = ''
    $versionFile = Join-Path $Root 'ProjectSettings\ProjectVersion.txt'
    if (Test-Path $versionFile) {
        $m = Select-String -Path $versionFile -Pattern 'm_EditorVersion:\s*(\S+)' | Select-Object -First 1
        if ($m) { $wanted = $m.Matches[0].Groups[1].Value }
    }

    $all = @()
    foreach ($base in $roots) {
        if (-not (Test-Path $base)) { continue }
        $all += Get-ChildItem $base -Directory -ErrorAction SilentlyContinue |
            ForEach-Object { Join-Path $_.FullName 'Editor\Unity.exe' }
    }
    $all = @($all | Where-Object { Test-Path $_ })

    if ($wanted) {
        $pattern = '\\' + [regex]::Escape($wanted) + '\\Editor\\Unity\.exe$'
        $exact = $all | Where-Object { $_ -match $pattern } | Select-Object -First 1
        if ($exact) { return $exact }
    }

    return ($all | Sort-Object -Descending | Select-Object -First 1)
}

if (-not $UnityExe) {
    $UnityExe = Find-UnityExe $ProjectPath
}

if (-not $UnityExe -or -not (Test-Path $UnityExe)) {
    Write-Host "[verify-play] Unity Editor not found."
    exit 2
}

# Geometry lives in baked Tilemap+Prefab assets: rebake from ASCII before the smoke test.
$bakeScript = Join-Path $PSScriptRoot 'bake_levels.ps1'
if (Test-Path $bakeScript) {
    Write-Host '[verify-play] baking level prefabs...'
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $bakeScript -ProjectPath $ProjectPath -UnityExe $UnityExe
    if ($LASTEXITCODE -ne 0) {
        Write-Host '[verify-play] level bake failed.'
        exit 3
    }
}

$log = Join-Path $ProjectPath 'Tools\unity_play.log'
if (Test-Path $log) { Remove-Item $log -Force }

# No -quit: the smoke test calls EditorApplication.Exit itself.
$unityArgs = @(
    '-batchmode',
    '-nographics',
    '-projectPath', "`"$ProjectPath`"",
    '-executeMethod', 'Puppeteers.EditorTools.RuntimeSmokeTest.RunFromCommandLine',
    '-logFile', "`"$log`""
)

Write-Host "[verify-play] Unity: $UnityExe"
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$proc = Start-Process -FilePath $UnityExe -ArgumentList $unityArgs -PassThru -NoNewWindow

if (-not $proc.WaitForExit($TimeoutSeconds * 1000)) {
    Write-Host "[verify-play] TIMEOUT after $TimeoutSeconds s - killing Unity" -ForegroundColor Yellow
    try { $proc.Kill() } catch { }
    $proc.WaitForExit(15000) | Out-Null
}

$sw.Stop()
Write-Host ("[verify-play] finished in {0:0}s, exit code {1}" -f $sw.Elapsed.TotalSeconds, $proc.ExitCode)

$text = ""
if (Test-Path $log) { $text = Get-Content $log -Raw }

$pass = $text -match '\[PUPPETEERS-SMOKE\] PASS'
$failMatch = [regex]::Match($text, '\[PUPPETEERS-SMOKE\] FAIL: ([^\r\n]+)')
$compileErrors = [regex]::Matches($text, 'error CS\d+')

Write-Host ''
Write-Host '=== RESULT ==='
Write-Host ("Compile errors: {0}" -f $compileErrors.Count)
if ($pass) {
    $passLine = [regex]::Match($text, '\[PUPPETEERS-SMOKE\] PASS[^\r\n]*')
    Write-Host ("Smoke:          {0}" -f $passLine.Value)
} else {
    Write-Host "Smoke:          FAILED or not reached"
}

if ($failMatch.Success) {
    Write-Host ("Reason:         {0}" -f $failMatch.Groups[1].Value.Trim())
}

if ($compileErrors.Count -gt 0) {
    $lines = Select-String -Path $log -Pattern 'error CS\d+' -ErrorAction SilentlyContinue
    $lines | Select-Object -First 10 | ForEach-Object { Write-Host ("  " + $_.Line.Trim()) }
}

Write-Host ''
if ($pass -and $compileErrors.Count -eq 0) {
    Write-Host 'VERDICT: the game boots and runs. Open 01_Tutorial and press Play.'
    exit 0
}

Write-Host 'VERDICT: not verified. Full log: Tools\unity_play.log'
exit 1
