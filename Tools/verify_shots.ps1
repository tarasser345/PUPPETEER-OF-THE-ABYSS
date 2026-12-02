# Screenshot smoke check: enters Play mode in batchmode WITH graphics, renders the
# tutorial and the foyer into PNG files (Tools/shots) and quits.
# Usage: powershell -ExecutionPolicy Bypass -File Tools\verify_shots.ps1

param(
    [string]$ProjectPath = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path,
    [string]$UnityExe = "",
    [int]$TimeoutSeconds = 240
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
    Write-Host "[verify-shots] Unity Editor not found."
    exit 2
}

# Geometry lives in baked Tilemap+Prefab assets: rebake from ASCII before screenshots.
$bakeScript = Join-Path $PSScriptRoot 'bake_levels.ps1'
if (Test-Path $bakeScript) {
    Write-Host '[verify-shots] baking level prefabs...'
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $bakeScript -ProjectPath $ProjectPath -UnityExe $UnityExe
    if ($LASTEXITCODE -ne 0) {
        Write-Host '[verify-shots] level bake failed.'
        exit 3
    }
}

$log = Join-Path $ProjectPath 'Tools\unity_shots.log'
if (Test-Path $log) { Remove-Item $log -Force }

$shots = Join-Path $ProjectPath 'Tools\shots'
if (Test-Path $shots) { Remove-Item $shots -Recurse -Force }

# NOTE: no -nographics on purpose: the camera must render real pixels.
$unityArgs = @(
    '-batchmode',
    '-projectPath', "`"$ProjectPath`"",
    '-executeMethod', 'Puppeteers.EditorTools.ShotRunner.RunFromCommandLine',
    '-logFile', "`"$log`"",
    '-screen-width', '1600',
    '-screen-height', '900'
)

Write-Host "[verify-shots] Unity: $UnityExe"
$proc = Start-Process -FilePath $UnityExe -ArgumentList $unityArgs -PassThru -NoNewWindow
if (-not $proc.WaitForExit($TimeoutSeconds * 1000)) {
    Write-Host "[verify-shots] TIMEOUT - killing Unity" -ForegroundColor Yellow
    try { $proc.Kill() } catch { }
    $proc.WaitForExit(15000) | Out-Null
}

$text = ""
if (Test-Path $log) { $text = Get-Content $log -Raw }

$pass = $text -match '\[SHOT-RUNNER\] PASS'
$compileErrors = [regex]::Matches($text, 'error CS\d+')
$pngs = @()
if (Test-Path $shots) {
    $pngs = @(Get-ChildItem $shots -Filter *.png -ErrorAction SilentlyContinue)
}

Write-Host ''
Write-Host '=== RESULT ==='
Write-Host ("Compile errors: {0}" -f $compileErrors.Count)
Write-Host ("Screenshots:    {0}" -f $pngs.Count)
foreach ($png in $pngs) { Write-Host ("  " + $png.Name + " (" + [math]::Round($png.Length/1KB) + " KB)") }
$reason = [regex]::Match($text, '\[SHOT-RUNNER\] (TIMEOUT|EXCEPTION[^\r\n]*)')
if ($reason.Success) { Write-Host ("Reason:         " + $reason.Groups[1].Value) }

Write-Host ''
if ($pass -and $pngs.Count -ge 2 -and $compileErrors.Count -eq 0) {
    Write-Host 'VERDICT: screenshots captured. See Tools\shots.'
    exit 0
}

Write-Host 'VERDICT: screenshots not captured. Full log: Tools\unity_shots.log'
exit 1
