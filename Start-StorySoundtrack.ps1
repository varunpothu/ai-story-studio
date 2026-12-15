param([ValidateSet('female','male')][string]$Voice='female')
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.local-audio-venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Run Start-LocalAudio.ps1 and Start-ExpressiveNarration.ps1 first.' }
& $python -m scripts.story_soundtrack --voice $Voice
if ($LASTEXITCODE -ne 0) { throw 'Soundtrack generation stopped.' }
Invoke-Item (Join-Path $PSScriptRoot "projects\local_cinema_v1\story_soundtrack\$Voice")
