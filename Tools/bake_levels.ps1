# Bake level geometry/decor into Prefab + Tilemap assets (editor-side, one-off or after level changes).
# Usage: powershell -ExecutionPolicy Bypass -File Tools\bake_levels.ps1
# NOTE: ASCII only - Windows PowerShell 5.1 reads BOM-less files as ANSI.

param(
    [string]$ProjectPath = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path,
    [string]$UnityExe = ""
)

$ErrorActionPreference = 'Stop'

function Find-UnityExe([string]$Root) {
    $versionFile = Join-Path $Root 'ProjectSettings\ProjectVersion.txt'
    $wanted = ''
    if (Test-Path $versionFile) {
        $m = Select-String -Path $versionFile -Pattern 'm_EditorVersion:\s*(\S+)' | Select-Object -First 1
        if ($m) { $wanted = $m.Matches[0].Groups[1].Value }
    }

    $candidates = @()
    foreach ($base in @('C:\Program Files\Unity\Hub\Editor', 'C:\Program Files\Unity')) {
        if (-not (Test-Path $base)) { continue }
        $candidates += Get-ChildItem $base -Directory -ErrorAction SilentlyContinue |
            ForEach-Object { Join-Path $_.FullName 'Editor\Unity.exe' }
    }

    $candidates = @($candidates | Where-Object { Test-Path $_ })
    if ($wanted) {
        $pattern = '\\' + [regex]::Escape($wanted) + '\\Editor\\Unity\.exe$'
        $exact = $candidates | Where-Object { $_ -match $pattern } | Select-Object -First 1
        if ($exact) { return $exact }
    }

    return ($candidates | Sort-Object -Descending | Select-Object -First 1)
}

if (-not $UnityExe) {
    $UnityExe = Find-UnityExe $ProjectPath
}

if (-not $UnityExe -or -not (Test-Path $UnityExe)) {
    Write-Host "[bake] Unity Editor not found."
    exit 2
}

$log = Join-Path $ProjectPath 'Tools\unity_bake.log'
if (Test-Path $log) { Remove-Item $log -Force }

$unityArgs = @(
    '-batchmode',
    '-quit',
    '-projectPath', "`"$ProjectPath`"",
    '-executeMethod', 'Puppeteers.EditorTools.LevelSceneBaker.BakeAll',
    '-logFile', "`"$log`""
)

Write-Host "[bake] Unity: $UnityExe"
Write-Host "[bake] Project: $ProjectPath"
$proc = Start-Process -FilePath $UnityExe -ArgumentList $unityArgs -Wait -PassThru -NoNewWindow
Write-Host ("[bake] exit code {0}" -f $proc.ExitCode)

$text = ""
if (Test-Path $log) { $text = Get-Content $log -Raw }
$errors = [regex]::Matches($text, 'error CS\d+')
$ok = $text -match 'LEVEL-BAKE OK'
if ($errors.Count -gt 0) {
    Write-Host '[bake] compile errors:'
    Select-String -Path $log -Pattern 'error CS\d+' | Select-Object -First 12 | ForEach-Object { Write-Host ('  ' + $_.Line.Trim()) }
}

if ($ok -and $errors.Count -eq 0) {
    Write-Host '[bake] OK'
    exit 0
}

Write-Host '[bake] FAILED - see Tools\unity_bake.log'
exit 1
