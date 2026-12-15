$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.local-audio-venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Run Start-LocalAudio.ps1 and Start-ExpressiveNarration.ps1 first.' }
& $python -m scripts.nursery_rhyme
if ($LASTEXITCODE -ne 0) { throw 'Rhyme generation stopped.' }
Invoke-Item (Join-Path $PSScriptRoot 'projects\local_cinema_v1\nursery_rhyme')
