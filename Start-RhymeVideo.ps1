$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.local-audio-venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Run Start-LocalAudio.ps1 first.' }
& $python -m scripts.rhyme_video
if ($LASTEXITCODE -ne 0) { throw 'Video rendering stopped.' }
Invoke-Item (Join-Path $PSScriptRoot 'projects\local_cinema_v1\nursery_rhyme\video\fox_rhyme_preview.mp4')
