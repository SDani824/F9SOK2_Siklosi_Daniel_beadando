Write-Host "=== Gyártócella Szolgáltatás Indítása ===" -ForegroundColor Cyan
if (!(Test-Path ".venv")) {
    python -m venv .venv
}
.\.venv\Scripts\Activate.ps1
python src/simulator.py
