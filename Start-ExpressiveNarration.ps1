$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.local-audio-venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Run Start-LocalAudio.ps1 first.' }
& $python -m pip install "praat-parselmouth>=0.4.5,<0.5"
if ($LASTEXITCODE -ne 0) { throw 'Pitch processing installation failed.' }
& $python -m scripts.expressive_narration
if ($LASTEXITCODE -ne 0) { throw 'Expressive narration test stopped.' }
Invoke-Item (Join-Path $PSScriptRoot 'projects\local_cinema_v1\expressive_auditions')
