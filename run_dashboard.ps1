# Starts the dashboard on this computer only:  .\run_dashboard.ps1      Stop it with Ctrl+C.
param([int]$Port = 8501, [switch]$NoBrowser)
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path '.\.venv\Scripts\Activate.ps1')) { Write-Host 'Run .\setup_windows.ps1 first.' -ForegroundColor Red; exit 1 }

$need = 'Models\Experimental\birds_image_v1\head.joblib', 'Models\Experimental\birds_image_v1\class_mapping.json', 'Models\Experimental\animals_image_v1\head.joblib', 'Models\Experimental\animals_image_v1\class_mapping.json', 'Models\Backbones\bioclip_vitb16_visual_fp16.pt'
$gone = $need | Where-Object { -not (Test-Path $_) }
if ($gone) { Write-Host 'These model files are missing:' -ForegroundColor Red; $gone | ForEach-Object { Write-Host "  $_" }; exit 1 }

$url = "http://localhost:$Port"
function Test-Dashboard {
    foreach ($h in '127.0.0.1', '[::1]') {
        try { if ((Invoke-WebRequest "http://${h}:$Port/_stcore/health" -UseBasicParsing -TimeoutSec 5).StatusCode -eq 200) { return $true } } catch { }
    }
    return $false
}
$up = Test-Dashboard
if ($up) { Write-Host "Something is already running at $url. Opening it."; if (-not $NoBrowser) { Start-Process $url }; exit 0 }

. .\.venv\Scripts\Activate.ps1
python -c "import streamlit, torch, open_clip, sklearn"
if ($LASTEXITCODE -ne 0) { Write-Host 'A package is missing. Run .\setup_windows.ps1 again.' -ForegroundColor Red; exit 1 }
Write-Host "Dashboard: $url   (the first photo is slow while the models load)" -ForegroundColor Green
# Headless stops Streamlit's first-run e-mail question. The page is opened by the small job below, once the app answers.
if (-not $NoBrowser) {
    $null = Start-Job -ArgumentList $url, $Port -ScriptBlock {
        param($url, $Port)
        foreach ($i in 1..60) {
            foreach ($h in '127.0.0.1', '[::1]') {
                try { if ((Invoke-WebRequest "http://${h}:$Port/_stcore/health" -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200) { Start-Process $url; return } } catch { }
            }
            Start-Sleep 1
        }
    }
}
python -m streamlit run frontend\streamlit_app.py --server.address localhost --server.port $Port --server.headless true
if ($LASTEXITCODE -ne 0) { Write-Host "The dashboard stopped with an error. Read the message above. If port $Port is in use, try: .\run_dashboard.ps1 -Port 8502" -ForegroundColor Red }
