$zip  = "https://github.com/rodr1gg/pctoolkit/archive/refs/heads/main.zip"
$base = "$env:LOCALAPPDATA\pctoolkit"
$venv = "$base\venv"

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    Write-Host "Instalando Python..." -ForegroundColor Cyan
    winget install --id Python.Python.3.12 -e --silent --accept-package-agreements --accept-source-agreements
    $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")
}

if (-not (Test-Path "$venv\Scripts\python.exe")) {
    py -m venv $venv
}

& "$venv\Scripts\python.exe" -m pip install --quiet --upgrade pip customtkinter pillow
& "$venv\Scripts\python.exe" -m pip install --quiet --upgrade --force-reinstall --no-deps $zip

Start-Process "$venv\Scripts\pythonw.exe" -ArgumentList "-m", "pctoolkit.app"