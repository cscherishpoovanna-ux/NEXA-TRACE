#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Starts the NEXA-TRACE demo environment with seeded data.

.DESCRIPTION
    This script sets up and starts a clean demo environment including:
    - Creates a fresh demo.db SQLite database
    - Runs database migrations
    - Seeds synthetic demo data (categories, buildings, locations, admin user)
    - Starts the Flask backend server
    - Starts the Vite frontend development server

.PRE-REQUISITES
    - Python 3.11+ with virtual environment
    - Node.js 18+
    - BOOTSTRAP_SUPERADMIN_PASSWORD environment variable set

.EXAMPLE
    # Set password and start demo
    $env:BOOTSTRAP_SUPERADMIN_PASSWORD = "DemoPass123!"
    .\scripts\start_demo.ps1

    # Or in one line
    $env:BOOTSTRAP_SUPERADMIN_PASSWORD = "DemoPass123!"; .\scripts\start_demo.ps1
#>

param(
    [string]$Password = $env:BOOTSTRAP_SUPERADMIN_PASSWORD,
    [string]$Email = $env:BOOTSTRAP_SUPERADMIN_EMAIL,
    [switch]$KillExisting,
    [switch]$NoSeed
)

# Set default email and password if not provided
if (-not $Email) {
    $Email = "demo@demo.com"
}
if (-not $Password) {
    $Password = "DemoPass123!"
}

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "NEXA-TRACE Demo Environment Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Change to backend directory
Set-Location (Join-Path $PSScriptRoot "..\backend")

# Function to kill processes on port
function Stop-ProcessOnPort {
    param([int]$Port)
    $pids = netstat -ano 2>$null | Select-String ":$Port\s" | ForEach-Object { $_ -split '\s+' | Select-Object -Last 1 }
    foreach ($pid in $pids) {
        if ($pid -and $pid -ne $PID) {
            Write-Host "Killing process $pid on port $Port" -ForegroundColor Yellow
            taskkill /PID $pid /F 2>$null | Out-Null
        }
    }
}

# Kill existing servers if requested
if ($KillExisting) {
    Write-Host "`nStopping existing servers..." -ForegroundColor Yellow
    Stop-ProcessOnPort -Port 5000  # Flask backend
    Stop-ProcessOnPort -Port 5173  # Vite dev server (HMR)
    Stop-ProcessOnPort -Port 5175  # Vite preview server
    Start-Sleep -Seconds 1
}

# Step 1: Create fresh demo database
Write-Host "`n[1/4] Creating fresh demo database..." -ForegroundColor Green
$backendDir = Join-Path $PSScriptRoot "..\backend"
$demoDbPath = Join-Path $backendDir "instance\demo.db"
if (Test-Path $demoDbPath) {
    Remove-Item $demoDbPath -Force
    Write-Host "Removed existing demo.db" -ForegroundColor Yellow
}
if (-not (Test-Path "$backendDir\instance")) {
    New-Item -ItemType Directory -Path "$backendDir\instance" -Force | Out-Null
}

# Set environment for demo database
# Use SQLite for demo to avoid requiring MySQL
# Use absolute path for SQLite database
$demoDbPath = Join-Path $backendDir "instance\demo.db"
$env:DATABASE_URI = "sqlite:///$demoDbPath"
$env:BOOTSTRAP_SUPERADMIN_EMAIL = $Email
$env:BOOTSTRAP_SUPERADMIN_PASSWORD = $Password
# Also set E2E environment variables for Playwright tests
$env:E2E_ADMIN_EMAIL = $Email
$env:E2E_ADMIN_PASSWORD = $Password

Write-Host "Demo credentials:" -ForegroundColor Yellow
Write-Host "  Email: $Email" -ForegroundColor Cyan
Write-Host "  Password: $Password" -ForegroundColor Cyan

# Step 2: Apply migrations
Write-Host "`n[2/4] Applying migrations..." -ForegroundColor Green
# Environment variables set above are inherited by Python subprocess
python -c "from app import create_app, db; app = create_app('development'); db.create_all()"
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Database initialization failed" -ForegroundColor Red
    exit 1
}

# Step 3: Seed demo data (unless -NoSeed)
if (-not $NoSeed) {
    Write-Host "`n[3/4] Seeding demo data..." -ForegroundColor Green
    python seed_data.py
    if ($LASTEXITCODE -ne 0) {
        Write-Host "WARNING: Seeding had issues, but continuing..." -ForegroundColor Yellow
    }
}

# Step 4: Start servers
Write-Host "`n[4/4] Starting servers..." -ForegroundColor Green
Write-Host "  Backend: http://localhost:5000" -ForegroundColor Gray
Write-Host "  Frontend: http://localhost:5175" -ForegroundColor Gray
Write-Host ""

# Start Flask backend
$flaskProcess = Start-Process -FilePath "python" -ArgumentList "-c", @"
from app import create_app
app = create_app('development')
app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)
"@ -WorkingDirectory (Split-Path $PSScriptRoot -Parent) -NoNewWindow

# Wait for backend to start
Write-Host "Waiting for backend to start..." -ForegroundColor Yellow
Start-Sleep -Seconds 3

# Start Vite frontend
$frontendDir = Join-Path $PSScriptRoot "..\frontend"
$viteProcess = Start-Process -FilePath "npm" -ArgumentList "run", "dev" -WorkingDirectory $frontendDir -NoNewWindow

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Demo Environment Running!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Dashboard: http://localhost:5175/dashboard" -ForegroundColor Cyan
Write-Host "  Admin Email: $Email" -ForegroundColor Cyan
Write-Host "  Admin Password: $Password" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press Ctrl+C to stop both servers" -ForegroundColor Yellow

# Wait for processes
try {
    while ($true) {
        if ($flaskProcess.HasExited -or $viteProcess.HasExited) {
            Write-Host "One or more servers stopped unexpectedly" -ForegroundColor Red
            break
        }
        Start-Sleep -Seconds 5
    }
}
finally {
    Write-Host "`nStopping servers..." -ForegroundColor Yellow
    $flaskProcess | Stop-Process -Force -ErrorAction SilentlyContinue
    $viteProcess | Stop-Process -Force -ErrorAction SilentlyContinue
}