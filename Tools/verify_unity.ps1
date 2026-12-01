# Automated project verification in Unity (batchmode).
# Usage: powershell -ExecutionPolicy Bypass -File Tools\verify_unity.ps1
# Requires an installed Unity Editor and an active license (sign in via Unity Hub).
# NOTE: ASCII only - Windows PowerShell 5.1 reads BOM-less files as ANSI.

param(
    [string]$ProjectPath = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path,
    [string]$UnityExe = ""
)

$ErrorActionPreference = 'Stop'

function Find-UnityExe([string]$Root) {
    $roots = @(
        'C:\Program Files\Unity\Hub\Editor',
        'C:\Program Files\Unity',
        'D:\Unity\Hub\Editor',
        'E:\Unity\Hub\Editor'
    )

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

    # Prefer the editor version declared by the project (ProjectVersion.txt).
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
    Write-Host "[verify] Unity Editor not found."
    Write-Host "         Install it via Unity Hub (Installs -> Install Editor)."
    exit 2
}

Write-Host "[verify] Unity: $UnityExe"
Write-Host "[verify] Project: $ProjectPath"

$log = Join-Path $ProjectPath 'Tools\unity_batch.log'
if (Test-Path $log) { Remove-Item $log -Force }

$unityArgs = @(
    '-batchmode',
    '-nographics',
    '-quit',
    '-projectPath', "`"$ProjectPath`"",
    '-executeMethod', 'Puppeteers.EditorTools.ProjectSetup.RunBatchSetup',
    '-logFile', "`"$log`""
)

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$proc = Start-Process -FilePath $UnityExe -ArgumentList $unityArgs -Wait -PassThru -NoNewWindow
$sw.Stop()
Write-Host ("[verify] Unity finished in {0:0}s, exit code {1}" -f $sw.Elapsed.TotalSeconds, $proc.ExitCode)

$text = ""
if (Test-Path $log) { $text = Get-Content $log -Raw }

$compileErrors = [regex]::Matches($text, 'error CS\d+')
$exceptions = [regex]::Matches($text, 'NullReferenceException|MissingReferenceException|UnassignedReferenceException')
$licenseFail = $text -match 'No valid Unity Editor license|License is not active|No valid Unity license'
$batchOk = $text -match '\[Puppeteers\] BATCH OK'

$tutorial = Join-Path $ProjectPath 'Assets\Game\Scenes\01_Tutorial.unity'
$arena = Join-Path $ProjectPath 'Assets\Game\Scenes\02_Arena.unity'
$tutorialOk = Test-Path $tutorial
$arenaOk = Test-Path $arena

Write-Host ''
Write-Host '=== RESULT ==='
Write-Host ("Compile errors:    {0}" -f $compileErrors.Count)
Write-Host ("Exceptions:        {0}" -f $exceptions.Count)
Write-Host ("Scene 01_Tutorial: {0}" -f $(if ($tutorialOk) { 'created' } else { 'MISSING' }))
Write-Host ("Scene 02_Arena:    {0}" -f $(if ($arenaOk) { 'created' } else { 'MISSING' }))
Write-Host ("Batch marker:      {0}" -f $(if ($batchOk) { 'BATCH OK' } else { 'not found' }))
if ($licenseFail) {
    Write-Host "License:           NOT ACTIVE - sign in to Unity Hub and retry."
}

if ($compileErrors.Count -gt 0) {
    Write-Host ''
    Write-Host 'First compile errors:'
    $lines = Select-String -Path $log -Pattern 'error CS\d+' -ErrorAction SilentlyContinue
    $lines | Select-Object -First 10 | ForEach-Object { Write-Host ("  " + $_.Line.Trim()) }
}

$ok = ($compileErrors.Count -eq 0) -and $tutorialOk -and $arenaOk -and (-not $licenseFail)
Write-Host ''
if ($ok) {
    Write-Host 'VERDICT: project compiles and scenes exist. Open 01_Tutorial and press Play.'
    exit 0
}

Write-Host 'VERDICT: action required. Full log: Tools\unity_batch.log'
exit 1
