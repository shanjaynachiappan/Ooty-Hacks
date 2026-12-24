# Prepares this folder on Windows. Run once:  .\setup_windows.ps1
# Creates .venv, installs the packages and checks the model files. Trains nothing.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$py = '.\.venv\Scripts\python.exe'

if (-not (Test-Path $py)) {
    $found = $null
    foreach ($v in '3.13', '3.12', '3.11') {
        try { $exe = & py "-$v" -c "import sys; print(sys.executable)" 2>$null } catch { $exe = $null }
        if ($LASTEXITCODE -eq 0 -and $exe) { $found = $exe; break }
    }
    if (-not $found) {
        try { $exe = & python -c "import sys; print(sys.executable if (3,11) <= sys.version_info[:2] <= (3,13) else '')" 2>$null } catch { $exe = $null }
        if ($exe) { $found = $exe }
    }
    if (-not $found) { Write-Host 'Python 3.11, 3.12 or 3.13 is needed (3.14 does not work: scikit-learn 1.6.1 has no package for it). Install one from https://www.python.org/downloads/ and run this again.' -ForegroundColor Red; exit 1 }
    Write-Host "Using $found"
    & $found -m venv .venv
    if ($LASTEXITCODE -ne 0) { Write-Host 'The virtual environment could not be created.' -ForegroundColor Red; exit 1 }
}

Write-Host 'Installing packages. The first time takes a few minutes.'
& $py -m pip install --disable-pip-version-check -q -r requirements.txt
if ($LASTEXITCODE -ne 0) { Write-Host 'Package installation failed. Read the message above, check the internet connection and run this again.' -ForegroundColor Red; exit 1 }

& $py -c "import streamlit, torch, torchvision, open_clip, sklearn, numpy, scipy, pandas, joblib, PIL, matplotlib; print('Packages load correctly')"
if ($LASTEXITCODE -ne 0) { Write-Host 'A package does not load. Read the message above.' -ForegroundColor Red; exit 1 }

& $py scripts\check_ready.py
if ($LASTEXITCODE -ne 0) { Write-Host 'Setup is not complete: see the lines above.' -ForegroundColor Red; exit 1 }
Write-Host 'Setup is complete. Start the dashboard with .\run_dashboard.ps1' -ForegroundColor Green
