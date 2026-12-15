param([switch]$FreeAccount)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.remote-venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Run Start-RemoteStudio.ps1 first.' }
$auth = @()
if ($FreeAccount) {
    if (!$env:STUDIO_HF_TOKEN) { $env:STUDIO_HF_TOKEN = [System.Net.NetworkCredential]::new('', (Read-Host 'Free no-billing Hugging Face token' -AsSecureString)).Password }
    $auth = @('--free-account')
}
function Studio { & $python -m scripts.animated_rhyme @args }
while ($true) {
    Write-Host '1 Plan / check images | 2 Inspect API | 3 Review source and generate one shot | 4 Review and approve clip | 5 Compose HD | 6 Compose scaled 4K | 0 Exit'
    $choice = Read-Host 'Choice'
    switch ($choice) {
        '0' { return }
        '1' { Studio plan }
        '2' { Studio inspect @auth }
        '3' {
            $n = Read-Host 'Shot number (1-5)'
            if ($n -notmatch '^[1-5]$') { continue }
            $sources = @('reference\hero.png','stills\001.png','stills\001.png','stills\002.png','stills\002.png')
            $src = Join-Path $PSScriptRoot ('projects\fox_remote_v1\' + $sources[([int]$n-1)])
            if (!(Test-Path $src)) { Write-Host "Missing $src"; continue }
            Invoke-Item (Join-Path $PSScriptRoot 'projects\fox_remote_v1\reference\hero.png')
            Invoke-Item $src
            if ((Read-Host 'Reviewed identity and source, consent to public demo upload and one free request? Type YES') -cne 'YES') { continue }
            Studio approve-source --shot $n --reviewed
            if ($LASTEXITCODE -ne 0) { continue }
            Studio generate --shot $n --allow-public-demo @auth
        }
        '4' {
            $n = Read-Host 'Shot number (1-5)'
            if ($n -notmatch '^[1-5]$') { continue }
            $clip = Join-Path $PSScriptRoot ('projects\local_cinema_v1\nursery_rhyme\animated\shot_{0:000}.mp4' -f [int]$n)
            if (!(Test-Path $clip)) { Write-Host 'Missing clip'; continue }
            Invoke-Item $clip
            if ((Read-Host 'Reviewed actual character and environment motion, identity, no artifacts? Type YES') -ceq 'YES') { Studio approve-clip --shot $n --reviewed }
        }
        '5' { Studio compose --size hd }
        '6' { Studio compose --size 4k }
    }
}
