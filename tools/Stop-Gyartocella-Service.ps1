Write-Host "=== Gyártócella Folyamatok Leállítása ===" -ForegroundColor Yellow
Stop-Process -Name "python" -Force -ErrorAction SilentlyContinue
Stop-Process -Name "streamlit" -Force -ErrorAction SilentlyContinue
Write-Host "Minden háttérfolyamat leállítva." -ForegroundColor Green
