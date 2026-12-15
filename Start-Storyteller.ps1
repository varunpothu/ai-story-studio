$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.local-audio-venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Run Start-LocalAudio.ps1 first.' }
& $python -m scripts.storyteller_test
if ($LASTEXITCODE -ne 0) { throw 'Narrator audition stopped.' }
Invoke-Item (Join-Path $PSScriptRoot 'projects\local_cinema_v1\storyteller_auditions')
