# Rodr1gg ToolsKit

Programa personal para servicio técnico de PC. Abre una ventana con botones para lanzar las herramientas de diagnóstico y mantenimiento más usadas, y un instalador de apps esenciales con un solo click.

## Ejecución

Abrí **PowerShell** y pegá:

```powershell
irm https://raw.githubusercontent.com/Rodr1gg/pctoolkit/main/pctoolkit/install.ps1 | iex
```

La primera vez instala Python (si no lo tiene) y las dependencias; las siguientes abre rápido y siempre descarga la última versión del repo.

**Requisitos:** Windows 10/11 con `winget` (App Installer) y conexión a internet.

## Funciones

| Botón | Qué hace |
|---|---|
| Test de rendimiento | Corre `winsat formal` y muestra los puntajes de Windows |
| Estado de discos | Salud, tipo y volúmenes con `Get-PhysicalDisk` y `Get-Volume` |
| CTT WinUtil | Abre la herramienta de Chris Titus Tech |
| Instalar apps esenciales | Ventana con checkboxes que instala las apps tildadas vía `winget` |

Los botones marcados con administrador piden confirmación de UAC al abrirse.

## Desarrollo local

```powershell
git clone https://github.com/rodr1gg/pctoolkit.git
cd pctoolkit
py -m pip install -e .
py -m pctoolkit.app
```

## Estructura

```
pctoolkit/
├── pyproject.toml
├── install.ps1
├── README.md
└── pctoolkit/
    ├── __init__.py
    ├── app.py
    ├── tools.json
    ├── apps.json
    └── assets/
        └── bg.gif
```
