$oldEAP = $ErrorActionPreference
$ErrorActionPreference = "Stop"

$zip  = "https://github.com/rodr1gg/pctoolkit/archive/refs/heads/main.zip"
$base = "$env:LOCALAPPDATA\pctoolkit"
$venv = "$base\venv"

function Invoke-Checked {
    param([string]$Command, [string[]]$Arguments)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $Command @Arguments
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prev
    }
    if ($code -ne 0) { throw "'$Command' fallo con codigo $code" }
}

function Test-Python312 {
    $py = Get-Command py -ErrorAction SilentlyContinue
    if (-not $py) { return $false }
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $py.Source -3.12 --version *> $null
        return ($LASTEXITCODE -eq 0)
    } finally {
        $ErrorActionPreference = $prev
    }
}

try {
    # python 3.12
    if (-not (Test-Python312)) {
        Write-Host "Instalando Python 3.12..." -ForegroundColor Cyan

        $winget = Get-Command winget -ErrorAction SilentlyContinue
        if (-not $winget) {
            throw "No se encontro winget. Instala 'App Installer' desde Microsoft Store o instala Python 3.12 manualmente."
        }

        Invoke-Checked -Command $winget.Source -Arguments @(
            "install", "--id", "Python.Python.3.12", "-e", "--silent",
            "--accept-package-agreements", "--accept-source-agreements"
        )

        $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
                    [Environment]::GetEnvironmentVariable("Path", "User")

        if (-not (Test-Python312)) {
            throw "Python se instalo pero no se detecta. Cerra y reabri PowerShell y ejecuta el comando de nuevo."
        }
    }
    $py = (Get-Command py).Source


    if (-not (Test-Path "$venv\Scripts\python.exe")) {
        Write-Host "Creando entorno virtual..." -ForegroundColor Cyan
        New-Item -ItemType Directory -Force -Path $base | Out-Null
        Invoke-Checked -Command $py -Arguments @("-3.12", "-m", "venv", $venv)
    }
    $python = "$venv\Scripts\python.exe"


    Write-Host "Instalando dependencias..." -ForegroundColor Cyan
    Invoke-Checked -Command $python -Arguments @(
        "-m", "pip", "install", "--quiet", "--upgrade", "pip", "customtkinter", "pillow"
    )


    Write-Host "Instalando Rodr1gg ToolsKit..." -ForegroundColor Cyan
    Invoke-Checked -Command $python -Arguments @(
        "-m", "pip", "install", "--quiet", "--upgrade", "--force-reinstall", "--no-deps", $zip
    )


    $pythonw = "$venv\Scripts\pythonw.exe"
    if (-not (Test-Path $pythonw)) { throw "No se encontro pythonw.exe en el entorno virtual." }

    Write-Host "Iniciando Rodr1gg ToolsKit..." -ForegroundColor Green
    Start-Process -FilePath $pythonw -ArgumentList "-m", "pctoolkit.app"
}
catch {
    Write-Host ""
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "La instalacion se detuvo." -ForegroundColor Red
    return
}
finally {
    $ErrorActionPreference = $oldEAP
}