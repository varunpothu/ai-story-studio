param([switch]$Install)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$env:HF_HUB_DISABLE_IMPLICIT_TOKEN = '1'
$python = Join-Path $PSScriptRoot '.remote-venv\Scripts\python.exe'
function Invoke-Studio {
    & $python @args
    if ($LASTEXITCODE -ne 0) { Write-Host "Stage stopped. Read the error above; no paid fallback will be attempted." -ForegroundColor Yellow }
}
if (!(Test-Path $python) -or $Install) {
    if (!(Get-Command py -ErrorAction SilentlyContinue)) { throw 'Install Python 3.11 from python.org first (enable the Python Launcher).' }
    py -3.11 -m venv .remote-venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the environment.' }
    & $python -m pip install -r requirements-remote.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
}
Write-Host 'AI Story Studio | Remote demo (not premium 4K)'
Write-Host 'No local GPU model downloads. Existing assets saved under projects\fox_remote_v1.'
Write-Host 'Only fictional, non-private prompts/images may be sent to public Spaces.'
Write-Host 'Free quotas may stop a request. No automatic paid fallback.'
if (!(Get-Command ffmpeg -ErrorAction SilentlyContinue) -or !(Get-Command ffprobe -ErrorAction SilentlyContinue)) {
    Write-Host 'FFmpeg/ffprobe missing on PATH; clip/music/preview steps require them.' -ForegroundColor Yellow
}
$project = 'fox_remote_v1'
Invoke-Studio -m scripts.run_studio prepare --pilot --project $project
$mode = Read-Host 'Use a verified free Hugging Face account with no billing/credit balance? (y/N, anonymous by default)'
$auth = @()
if ($mode -eq 'y') {
    if (!$env:STUDIO_HF_TOKEN) { throw 'Set STUDIO_HF_TOKEN securely in your current environment before choosing authenticated mode.' }
    $auth = @('--free-account')
}
while ($true) {
    Write-Host "
1 Inspect remote API
2 Generate reference
3 Approve reference after review
4 Generate still (shot number)
5 Approve all stills after review
6 Generate motion (shot number)
7 Approve all clips after review
8 Generate original score
9 Generate narration (requires optional CPU TTS install)
10 Approve audio after review
11 Compose demo preview
12 Open project folder
Q Quit"
    $choice = Read-Host 'Choose'
    if ($choice -eq 'q') { break }
    switch ($choice) {
        '1' {
            $stage = Read-Host 'reference/still/clip/music'
            Invoke-Studio -m scripts.remote_studio inspect --inspect-stage $stage @auth
        }
        { $_ -in '2','4','6','8' } {
            $stage = @{ '2'='reference'; '4'='still'; '6'='clip'; '8'='music' }[$choice]
            $extra = @()
            if ($stage -in 'still','clip') { $extra = @('--shot',(Read-Host 'Shot 1 or 2')) }
            if ((Read-Host 'Confirm original non-private assets may be sent to the public demo (type YES)') -eq 'YES') {
                Invoke-Studio -m scripts.remote_studio $stage --allow-public-demo @extra @auth
            } else { Write-Host "Generation cancelled: confirmation not accepted." -ForegroundColor Yellow }
        }
        { $_ -in '3','5','7','10' } {
            $stage = @{ '3'='reference'; '5'='stills'; '7'='clips'; '10'='audio' }[$choice]
            if ((Read-Host "Have you inspected the $stage files and accepted their quality? Type YES") -eq 'YES') {
                Invoke-Studio -m scripts.run_studio approve --project $project --asset $stage --reviewed
            }
        }
        '9' { Invoke-Studio -m scripts.run_studio voices --project $project }
        '11' { Invoke-Studio -m scripts.remote_studio preview }
        '12' { Invoke-Item (Join-Path $PSScriptRoot "projects\$project") }
        default { Write-Host 'Unknown selection.' }
    }
}
