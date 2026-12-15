param([switch]$Generate)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.local-image-venv\Scripts\python.exe'
$disk = Get-PSDrive -Name (Get-Item $PSScriptRoot).PSDrive.Name
if ($disk.Free -lt 10GB) { throw 'At least 10 GiB free project disk space required.' }
if (!(Test-Path $python)) {
    py -3.11 -m venv .local-image-venv
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed.' }
}
& $python -m pip install -r requirements-local-image.txt
if ($LASTEXITCODE -ne 0) { throw 'Local image dependency installation failed.' }
if ($Generate) {
    & $python -m scripts.local_image_test --generate
} else {
    & $python -m scripts.local_image_test
}
exit $LASTEXITCODE
