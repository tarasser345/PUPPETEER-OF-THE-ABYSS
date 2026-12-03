<#
.SYNOPSIS
    Статическая компиляция Assembly-CSharp без запуска Unity (параллельно-безопасно).

.DESCRIPTION
    Unity во время параллельных агентов запускать нельзя, а поймать ошибку компиляции
    до приёмки хочется. Скрипт берёт Unity-сгенерированный `Assembly-CSharp.csproj`,
    добавляет в него все .cs из `Assets/Game/Scripts`, которые ещё не перечислены
    (новые файлы агентов), собирает через установленный .NET SDK и удаляет временный проект.

.EXAMPLE
    pwsh -File Tools/staging/ideas/verify_compile.ps1
    pwsh -File Tools/staging/ideas/verify_compile.ps1 -KeepArtifacts

.NOTES
    Требования: `dotnet` в PATH и установленный Unity 6000.3.26f1 (ссылки в csproj абсолютные).
    Код возврата 1 — есть ошибки компиляции.
#>
param(
    [switch]$KeepArtifacts
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
$project = Join-Path $root 'Assembly-CSharp.csproj'
$tempProject = Join-Path $root 'Assembly-CSharp.ideas.csproj'

if (-not (Test-Path $project)) {
    Write-Host "SKIP: $project not found (Unity has not generated it yet)"
    exit 0
}

function Get-ProjectCompileFiles([string]$path) {
    $text = Get-Content $path -Raw
    $matches = [regex]::Matches($text, '<Compile Include="([^"]+)"\s*/>')
    $files = @()
    foreach ($m in $matches) {
        $files += ($m.Groups[1].Value -replace '\\', '/')
    }
    return $files
}

$known = Get-ProjectCompileFiles $project
$all = Get-ChildItem (Join-Path $root 'Assets/Game/Scripts') -Recurse -Filter '*.cs' |
    ForEach-Object { $_.FullName.Substring($root.Length + 1) -replace '\\', '/' }
$missing = @($all | Where-Object { $known -notcontains $_ })

$text = Get-Content $project -Raw
if ($missing.Count -gt 0) {
    $items = ($missing | ForEach-Object { '    <Compile Include="' + ($_ -replace '/', '\') + '" />' }) -join "`r`n"
    $block = "  <ItemGroup>`r`n$items`r`n  </ItemGroup>`r`n</Project>"
    $text = [regex]::Replace($text, '</Project>\s*$', $block)
    Write-Host ("added to compile: " + ($missing -join ', '))
}

Set-Content -Path $tempProject -Value $text -Encoding utf8
$failed = $false
try {
    $output = & dotnet build $tempProject -v:q /nologo 2>&1 | Out-String
    Write-Host $output.Trim()
    $failed = $LASTEXITCODE -ne 0
} finally {
    if (-not $KeepArtifacts) {
        Remove-Item $tempProject -ErrorAction SilentlyContinue
    }
}

if ($failed) {
    Write-Host "COMPILE: FAILED"
    exit 1
}

Write-Host "COMPILE: OK"
exit 0
