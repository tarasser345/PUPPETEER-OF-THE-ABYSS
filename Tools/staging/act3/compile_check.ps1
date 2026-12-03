# Compile-check the runtime + editor C# assemblies without opening Unity.
#
# Why: the checked-in Assembly-CSharp.csproj / Assembly-CSharp-Editor.csproj are generated
# by Unity and list files explicitly, so brand-new .cs files (e.g. from parallel agents) are
# missing from them until the root agent re-imports the project. This script builds temporary
# copies of the project files whose Compile items are globs over Assets/Game/**/*.cs and
# compiles them with plain dotnet/csc against the Unity DLLs from the real csproj.
# The editor project references the freshly built runtime project, so cross-assembly API
# (e.g. LevelBuilder.StaticTint used by LevelSceneBaker) is checked against current sources.
#
# Usage: powershell -ExecutionPolicy Bypass -File Tools\staging\act3\compile_check.ps1
# Exit code 0 = 0 errors in both assemblies. Warnings are printed but do not fail the check.
# NOTE: this does NOT replace the root agent's Unity compile; it is a fast syntax/type gate.
# Temporary projects are named *.csproj (gitignored) and deleted afterwards.

param(
    [string]$ProjectPath = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path,
    [switch]$RuntimeOnly
)

$ErrorActionPreference = 'Stop'

$runtimeCsproj = Join-Path $ProjectPath 'Assembly-CSharp.csproj'
$editorCsproj = Join-Path $ProjectPath 'Assembly-CSharp-Editor.csproj'
if (-not (Test-Path $runtimeCsproj)) {
    Write-Host "[compile] missing $runtimeCsproj - open the project in Unity once."
    exit 2
}

$tmp = Join-Path ([System.IO.Path]::GetTempPath()) 'puppeteers_act3_compile'
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
$runtimeCheck = Join-Path $ProjectPath 'PuppeteersAct3Runtime.csproj'
$editorCheck = Join-Path $ProjectPath 'PuppeteersAct3Editor.csproj'
$objDir = Join-Path $tmp 'obj\'
$binDir = Join-Path $tmp 'bin\'

function New-GlobProject {
    param([string]$Source, [string]$Folder, [string]$ReplaceRef)

    $text = [System.IO.File]::ReadAllText($Source)
    $script:counter = 0
    $prefix = '<Compile Include="' + $Folder + '\'
    $evaluator = {
        param($match)
        $script:counter++
        if ($script:counter -eq 1) { return '<Compile Include="' + $Folder + '\**\*.cs" />' }
        return ''
    }
    $text = [regex]::Replace($text, [regex]::Escape($prefix) + '[^"]*" />', $evaluator)
    if (-not $ReplaceRef) { return [pscustomobject]@{ Text = $text; Included = $script:counter } }
    $text = $text.Replace('<ProjectReference Include="Assembly-CSharp.csproj" />', $ReplaceRef)
    return [pscustomobject]@{ Text = $text; Included = $script:counter }
}

$runtime = New-GlobProject -Source $runtimeCsproj -Folder 'Assets\Game\Scripts' -ReplaceRef ''
if ($runtime.Included -eq 0) {
    Write-Host '[compile] no Compile items found in the generated runtime csproj.'
    exit 2
}

$exit = 0
try {
    [System.IO.File]::WriteAllText($runtimeCheck, $runtime.Text)
    Write-Host '[compile] runtime sources: Assets\Game\Scripts\**\*.cs'
    & dotnet build $runtimeCheck -p:BaseIntermediateOutputPath="$objDir" -p:OutputPath="$binDir" -v:q -nologo 2>&1 |
        ForEach-Object { $line = $_; if ($line -match 'error CS|warning CS|Ошибок|Предупреждений') { Write-Host $line } }
    $exit = $LASTEXITCODE
    if ($exit -ne 0) { Write-Host '[compile] runtime FAIL'; exit $exit }

    if (-not $RuntimeOnly -and (Test-Path $editorCsproj)) {
        $editor = New-GlobProject -Source $editorCsproj -Folder 'Assets\Game\Editor' `
            -ReplaceRef '<ProjectReference Include="PuppeteersAct3Runtime.csproj" />'
        [System.IO.File]::WriteAllText($editorCheck, $editor.Text)
        Write-Host '[compile] editor sources: Assets\Game\Editor\**\*.cs'
        & dotnet build $editorCheck -p:BaseIntermediateOutputPath="$objDir\editor\\" -p:OutputPath="$binDir\editor\\" -v:q -nologo 2>&1 |
            ForEach-Object { $line = $_; if ($line -match 'error CS|warning CS|Ошибок|Предупреждений') { Write-Host $line } }
        $exit = $LASTEXITCODE
        if ($exit -ne 0) { Write-Host '[compile] editor FAIL'; exit $exit }
    }
} finally {
    Remove-Item $runtimeCheck -Force -ErrorAction SilentlyContinue
    Remove-Item $editorCheck -Force -ErrorAction SilentlyContinue
}

if ($RuntimeOnly) {
    Write-Host '[compile] PASS - 0 errors (runtime)'
} else {
    Write-Host '[compile] PASS - 0 errors (runtime + editor)'
}
exit 0
