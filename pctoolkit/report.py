import base64
import datetime
import html
import json
import re
import subprocess
from pathlib import Path

PS_SCRIPT = r"""
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ErrorActionPreference = 'SilentlyContinue'
$cs   = Get-CimInstance Win32_ComputerSystem
$os   = Get-CimInstance Win32_OperatingSystem
$bios = Get-CimInstance Win32_BIOS
$cpu  = Get-CimInstance Win32_Processor | Select-Object -First 1
$lic  = Get-CimInstance SoftwareLicensingProduct -Filter "PartialProductKey IS NOT NULL AND Name LIKE 'Windows%'" | Select-Object -First 1
[pscustomobject]@{
  Desktop   = [Environment]::GetFolderPath('Desktop')
  Equipo    = "$($cs.Manufacturer) $($cs.Model)"
  Serie     = $bios.SerialNumber
  Windows   = "$($os.Caption) (build $($os.BuildNumber))"
  Licencia  = $(if ($lic.LicenseStatus -eq 1) { 'Activada' } else { 'No activada / no verificable' })
  Instalado = $os.InstallDate.ToString('yyyy-MM-dd')
  Arranque  = $os.LastBootUpTime.ToString('yyyy-MM-dd HH:mm')
  CPU       = "$($cpu.Name.Trim()) - $($cpu.NumberOfCores) nucleos / $($cpu.NumberOfLogicalProcessors) hilos"
  RAM       = @("Total: {0} GB" -f [math]::Round($cs.TotalPhysicalMemory/1GB, 1)) + @(Get-CimInstance Win32_PhysicalMemory | ForEach-Object { "{0} GB - {1} MHz - {2}" -f [math]::Round($_.Capacity/1GB), $_.Speed, $_.Manufacturer })
  GPU       = @(Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name })
  Discos    = @(Get-PhysicalDisk | ForEach-Object { "{0} - {1} - {2} GB - Salud: {3}" -f $_.FriendlyName, $_.MediaType, [math]::Round($_.Size/1GB), $_.HealthStatus })
  Volumenes = @(Get-Volume | Where-Object { $_.DriveLetter } | ForEach-Object { "{0}: {1} GB libres de {2} GB" -f $_.DriveLetter, [math]::Round($_.SizeRemaining/1GB), [math]::Round($_.Size/1GB) })
} | ConvertTo-Json -Depth 3
"""

FIELDS = [
    ("Equipo", "Equipo"),
    ("Serie", "N.º de serie"),
    ("Windows", "Sistema operativo"),
    ("Licencia", "Licencia de Windows"),
    ("Instalado", "Windows instalado el"),
    ("Arranque", "Último arranque"),
    ("CPU", "Procesador"),
    ("RAM", "Memoria RAM"),
    ("GPU", "Gráficos"),
    ("Discos", "Discos"),
    ("Volumenes", "Unidades"),
]

TEMPLATE = """<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<title>Informe técnico - %EQUIPO%</title>
<style>
body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6fa;color:#1a1d24;margin:0;padding:32px}
.card{max-width:760px;margin:auto;background:#fff;border-radius:14px;padding:32px;box-shadow:0 4px 24px #0001}
h1{margin:0 0 4px;font-size:26px}
.sub{color:#4f8cff;font-weight:600;margin-bottom:4px}
.date{color:#8b93a1;font-size:13px;margin-bottom:24px}
table{width:100%;border-collapse:collapse}
th{width:200px;text-align:left;color:#555;font-weight:600}
th,td{padding:10px 8px;border-bottom:1px solid #e6e9f0;vertical-align:top;font-size:14px}
@media print{body{background:#fff;padding:0}.card{box-shadow:none}}
</style></head><body><div class="card">
<h1>Informe técnico del equipo</h1>
<div class="sub">Rodr1gg ToolsKit</div>
<div class="date">Generado el %FECHA%</div>
<table>%ROWS%</table>
</div></body></html>"""


def _val(v):
    if v is None or v == "":
        return "-"
    if isinstance(v, list):
        return "<br>".join(html.escape(str(x)) for x in v) or "-"
    return html.escape(str(v))


def generate_report():
    enc = base64.b64encode(PS_SCRIPT.encode("utf-16-le")).decode()
    r = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc],
        capture_output=True, timeout=120, creationflags=subprocess.CREATE_NO_WINDOW,
    )
    out = r.stdout.decode("utf-8-sig", errors="replace").strip()
    if r.returncode != 0 or not out:
        raise RuntimeError(r.stderr.decode("utf-8", errors="replace")[:300] or "Sin datos")
    d = json.loads(out)

    rows = "".join(
        f"<tr><th>{label}</th><td>{_val(d.get(key))}</td></tr>" for key, label in FIELDS
    )
    now = datetime.datetime.now()
    page = (TEMPLATE
            .replace("%EQUIPO%", html.escape(d.get("Equipo") or "PC"))
            .replace("%FECHA%", now.strftime("%d/%m/%Y %H:%M"))
            .replace("%ROWS%", rows))

    name = re.sub(r"[^\w\-]+", "_", d.get("Equipo") or "PC").strip("_")
    path = Path(d.get("Desktop") or Path.home()) / f"Informe_{name}_{now:%Y-%m-%d}.html"
    path.write_text(page, encoding="utf-8")
    return path