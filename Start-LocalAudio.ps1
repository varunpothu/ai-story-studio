$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.local-audio-venv\Scripts\python.exe'
if (!(Test-Path $python)) {
    py -3.11 -m venv .local-audio-venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create audio environment' }
}
& $python -m pip install -r requirements-local-audio.txt
if ($LASTEXITCODE -ne 0) { throw 'Audio dependency installation failed' }
& $python -m scripts.local_production voice
if ($LASTEXITCODE -ne 0) { throw 'Voice generation stopped' }
& $python -m scripts.local_production score
if ($LASTEXITCODE -ne 0) { throw 'Score generation stopped' }
Invoke-Item (Join-Path $PSScriptRoot 'projects\local_cinema_v1')
