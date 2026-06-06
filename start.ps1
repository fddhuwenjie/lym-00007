# WebAssembly Parser API Server Launcher
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = 'Continue'

Write-Host "`n================================================" -ForegroundColor Cyan
Write-Host "  WebAssembly Parser API Server" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Function to find Python
function Find-Python {
    $pythonPaths = @(
        "python",
        "python3",
        "py",
        "C:\Python39\python.exe",
        "C:\Python310\python.exe",
        "C:\Python311\python.exe",
        "C:\Python312\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python39\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python310\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:USERPROFILE\anaconda3\python.exe",
        "$env:USERPROFILE\anaconda3\envs\TraeAI-2\python.exe",
        "$env:USERPROFILE\miniconda3\python.exe",
        "$env:USERPROFILE\miniconda3\envs\TraeAI-2\python.exe",
        "C:\ProgramData\Anaconda3\python.exe",
        "C:\ProgramData\Anaconda3\envs\TraeAI-2\python.exe",
        "C:\ProgramData\Miniconda3\python.exe",
        "C:\ProgramData\Miniconda3\envs\TraeAI-2\python.exe"
    )

    foreach ($path in $pythonPaths) {
        try {
            if (Get-Command $path -ErrorAction SilentlyContinue) {
                $cmd = Get-Command $path -ErrorAction SilentlyContinue
                # Check if it's not the Windows Store stub
                if ($cmd.Source -notmatch "WindowsApps") {
                    return $cmd.Source
                }
            }
        } catch {
            continue
        }
    }
    return $null
}

# Find Python
Write-Host "Looking for Python..." -ForegroundColor Yellow
$pythonExe = Find-Python

if (-not $pythonExe) {
    Write-Host "ERROR: Python not found!" -ForegroundColor Red
    Write-Host "Please install Python 3.8+ from https://python.org" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "Found Python at: $pythonExe" -ForegroundColor Green

# Check Python version
Write-Host "`nChecking Python version..." -ForegroundColor Yellow
$versionOutput = & $pythonExe --version 2>&1
Write-Host "$versionOutput" -ForegroundColor Gray

# Install Flask if needed
Write-Host "`nChecking/installing Flask..." -ForegroundColor Yellow
& $pythonExe -m pip install flask --quiet 2>&1 | Out-Null
Write-Host "Flask is ready." -ForegroundColor Green

# Change to script directory
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

# Start the server
Write-Host "`nStarting server on http://localhost:8007" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Gray
Write-Host "`n================================================" -ForegroundColor Cyan
Write-Host ""

try {
    & $pythonExe server.py
} catch {
    Write-Host "`nError running server: $_" -ForegroundColor Red
    Read-Host "Press Enter to exit"
}
