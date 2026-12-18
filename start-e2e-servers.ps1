# E2E Server Startup Script
# Starts both Flask backend and Vite frontend for E2E testing

param(
    [string]$AdminEmail = "admin@nexatrace.test",
    [string]$AdminPassword = "DemoPass123!"
)

$ErrorActionPreference = "Stop"

# Set environment variables
$env:DATABASE_URL = "sqlite:///instance/e2e.db"
$env:FLASK_ENV = "development"
$env:BOOTSTRAP_SUPERADMIN_PASSWORD = $AdminPassword
$env:E2E_ADMIN_PASSWORD = $AdminPassword
$env:E2E_ADMIN_EMAIL = $AdminEmail

# Change to backend directory
Set-Location "C:\Projects\NEXA-TRACE\backend"

Write-Host "Running E2E database setup..."
python scripts\e2e_setup.py
if ($LASTEXITCODE -ne 0) {
    Write-Error "E2E database setup failed"
    exit 1
}
Write-Host "Database setup complete."

# Start Flask backend
Write-Host "Starting Flask backend on port 5000..."
Start-Process -FilePath "python" -ArgumentList "-c", "from app import create_app; app = create_app('development'); app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)" -NoNewWindow

# Wait for backend to start
Start-Sleep -Seconds 3

# Start Vite frontend
Write-Host "Starting Vite frontend on port 5175..."
Set-Location "C:\Projects\NEXA-TRACE\frontend"
npm run dev