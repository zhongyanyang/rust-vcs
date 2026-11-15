[CmdletBinding()]
param(
    [switch]$IncludeThreeWay,
    [switch]$PauseBetweenSteps
)

$ErrorActionPreference = 'Stop'
$projectRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$vcsExe = Join-Path $projectRoot 'target\debug\myvcs.exe'
if (-not (Test-Path -LiteralPath $vcsExe -PathType Leaf)) {
    throw 'Build the project first: cargo build --offline'
}

$runName = 'run-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N').Substring(0, 8)
$runRoot = Join-Path $PSScriptRoot ('demo-runs\' + $runName)
$demoRepo = Join-Path $runRoot 'repository'
$null = New-Item -ItemType Directory -Path $demoRepo
$utf8NoBom = [System.Text.UTF8Encoding]::new($false)

function Write-DemoFile([string]$Name, [string]$Content) {
    [System.IO.File]::WriteAllText((Join-Path $demoRepo $Name), $Content, $utf8NoBom)
}

function Invoke-Vcs {
    Write-Host ('myvcs ' + ($args -join ' ')) -ForegroundColor Cyan
    & $vcsExe @args
    if ($LASTEXITCODE -ne 0) {
        throw ('myvcs failed with exit code ' + $LASTEXITCODE)
    }
}

function Show-Step([string]$Title) {
    if ($PauseBetweenSteps) {
        $null = Read-Host 'Press Enter for the next scene'
    }
    Write-Host "`n$Title" -ForegroundColor Yellow
}

Start-Transcript -Path (Join-Path $runRoot 'transcript.txt') | Out-Null
Push-Location -LiteralPath $demoRepo
try {
    Show-Step '1. Save v1'
    Invoke-Vcs init
    Write-DemoFile 'notes.txt' "OS project v1`n"
    Invoke-Vcs status
    Invoke-Vcs add notes.txt
    Invoke-Vcs commit -m 'save v1'
    Invoke-Vcs branch baseline

    Show-Step '2. Inspect and save changes'
    Write-DemoFile 'notes.txt' "OS project v2 with version tracking`n"
    Invoke-Vcs status
    Invoke-Vcs diff notes.txt
    Invoke-Vcs add notes.txt
    Invoke-Vcs commit -m 'save v2'

    Show-Step '3. Switch branches and fast-forward merge'
    Invoke-Vcs branch feature
    Invoke-Vcs checkout feature
    Write-DemoFile 'feature.txt' "Created on the feature branch`n"
    Invoke-Vcs add feature.txt
    Invoke-Vcs commit -m 'add feature file'
    Invoke-Vcs checkout main
    Write-Host ('feature.txt on main before merge: ' + (Test-Path -LiteralPath 'feature.txt'))
    Invoke-Vcs merge feature
    Write-Host ('feature.txt on main after merge: ' + (Test-Path -LiteralPath 'feature.txt'))

    if ($IncludeThreeWay) {
        Show-Step '4. Merge diverged histories with different file changes'
        Invoke-Vcs branch parallel
        Invoke-Vcs checkout parallel
        Write-DemoFile 'parallel.txt' "Change made on parallel`n"
        Invoke-Vcs add parallel.txt
        Invoke-Vcs commit -m 'parallel change'
        Invoke-Vcs checkout main
        Write-DemoFile 'main.txt' "Change made on main`n"
        Invoke-Vcs add main.txt
        Invoke-Vcs commit -m 'main change'
        Invoke-Vcs merge parallel
        Write-Host 'Both files exist after the three-way merge:'
        Get-Item -LiteralPath 'main.txt', 'parallel.txt' | Select-Object Name, Length | Format-Table -AutoSize | Out-Host
        $mergeId = (Get-Content -LiteralPath '.myvcs\refs\heads\main' -Raw).Trim()
        Write-Host ('Merge commit ID: ' + $mergeId)
    }

    Show-Step '5. Remove a tracked file and inspect repository health'
    Invoke-Vcs rm feature.txt
    Invoke-Vcs commit -m 'remove feature file'
    Invoke-Vcs verify
    Invoke-Vcs gc
    Invoke-Vcs verify
    Invoke-Vcs log

    Show-Step '6. Restore v1'
    Invoke-Vcs reset baseline --hard
    Get-Content -LiteralPath 'notes.txt' | Out-Host
    Invoke-Vcs status
    Invoke-Vcs branch -d feature
    Invoke-Vcs branch
    Invoke-Vcs verify
    Write-Host ('Demo repository: ' + $demoRepo)
}
finally {
    Pop-Location
    Stop-Transcript | Out-Null
}

Write-Host ('Transcript: ' + (Join-Path $runRoot 'transcript.txt'))
