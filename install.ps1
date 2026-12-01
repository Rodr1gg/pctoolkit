$oldEAP = $ErrorActionPreference
$ErrorActionPreference = "Stop"

$zip  = "https://github.com/rodr1gg/pctoolkit/archive/refs/heads/main.zip"
$base = "$env:LOCALAPPDATA\pctoolkit"
$venv = "$base\venv"
$ownPython = "$base\python\python.exe"

function Invoke-Checked {
    param([string]$Command, [string[]]$Arguments)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try { & $Command @Arguments; $code = $LASTEXITCODE }
    finally { $ErrorActionPreference = $prev }
    if ($code -ne 0) { throw "'$Command' fallo con codigo $code" }
}

function Test-PythonExe {
    param([string]$Exe)
    if (-not $Exe -or -not (Test-Path $Exe)) { return $false }
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $Exe -c "import sys, tkinter, venv; sys.exit(0 if sys.version_info[:2]==(3,12) else 1)" *> $null
        return ($LASTEXITCODE -eq 0)
    } catch { return $false }
    finally { $ErrorActionPreference = $prev }
}

function Find-Python312 {
    if (Test-PythonExe $ownPython) { return $ownPython }
    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py) {
        $prev = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        try { $exe = (& $py.Source -3.12 -c "import sys;print(sys.executable)" 2>$null | Select-Object -First 1) }
        catch { $exe = $null }
        finally { $ErrorActionPreference = $prev }
        if (Test-PythonExe $exe) { return $exe }
    }
    return $null
}

function Install-Python312 {
    if (-not [Environment]::Is64BitOperatingSystem) {
        throw "Este programa requiere Windows de 64 bits."
    }
    $url = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe"
    $installer = Join-Path $env:TEMP "python-3.12.10-amd64.exe"

    Write-Host "Descargando Python 3.12..." -ForegroundColor Cyan
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $pp = $ProgressPreference
    $ProgressPreference = "SilentlyContinue"
    try { Invoke-WebRequest -Uri $url -OutFile $installer -UseBasicParsing }
    finally { $ProgressPreference = $pp }

    Write-Host "Instalando Python 3.12 (aprox. 1 minuto)..." -ForegroundColor Cyan
    $p = Start-Process -FilePath $installer -Wait -PassThru -ArgumentList @(
        "/quiet", "InstallAllUsers=0", "TargetDir=`"$base\python`"",
        "PrependPath=0", "Include_launcher=0", "Include_test=0",
        "Include_doc=0", "Shortcuts=0", "AssociateFiles=0"
    )
    Remove-Item $installer -Force -ErrorAction SilentlyContinue
    if ($p.ExitCode -ne 0) { throw "El instalador de Python fallo con codigo $($p.ExitCode)" }
}

try {
    $pyExe = Find-Python312
    if (-not $pyExe) {
        New-Item -ItemType Directory -Force -Path $base | Out-Null
        Install-Python312
        if (-not (Test-PythonExe $ownPython)) {
            throw "Python se instalo pero no funciona correctamente. Revisa conexion/antivirus y ejecuta el comando de nuevo."
        }
        $pyExe = $ownPython
    }

    if (-not (Test-Path "$venv\Scripts\python.exe")) {
        Write-Host "Creando entorno virtual..." -ForegroundColor Cyan
        New-Item -ItemType Directory -Force -Path $base | Out-Null
        Invoke-Checked -Command $pyExe -Arguments @("-m", "venv", $venv)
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