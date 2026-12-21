# Einrichtung des Diktiertools unter Windows / Setup of the dictation tool on Windows
# Aufruf ueber Setup-Windows.bat (Doppelklick) oder:
#   powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 [-Yes] [-NoTest] [-NoStart]
param(
    [switch]$Yes,      # alle Rueckfragen mit Ja beantworten (z. B. wenn Claude die Einrichtung macht)
    [switch]$NoTest,   # Selbsttest ueberspringen
    [switch]$NoStart   # Tool am Ende nicht starten
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Say($de, $en) { Write-Host ""; Write-Host "==> $de" -ForegroundColor Cyan; if ($en) { Write-Host "    $en" } }
function Ask($question) {
    if ($Yes) { return $true }
    $a = Read-Host "$question [J/n] (Y/n)"
    return ($a -eq '' -or $a -match '^[jJyY]')
}
function Has-Winget { return [bool](Get-Command winget -ErrorAction SilentlyContinue) }

# ------------------------------------------------------------------ Python
function Test-Python($cmd, $argsList) {
    try {
        $out = & $cmd @argsList -c "import sys; print(sys.executable if sys.version_info >= (3,10) else '')" 2>$null
        if ($LASTEXITCODE -eq 0 -and $out -and ($out -notmatch 'WindowsApps')) { return $out.Trim() }
    } catch {}
    return $null
}
function Find-Python {
    foreach ($v in '3.13', '3.12', '3.14', '3.11', '3.10') {
        if (Get-Command py -ErrorAction SilentlyContinue) {
            $p = Test-Python 'py' @("-$v"); if ($p) { return $p }
        }
    }
    foreach ($c in 'python', 'python3') {
        if (Get-Command $c -ErrorAction SilentlyContinue) { $p = Test-Python $c @(); if ($p) { return $p } }
    }
    foreach ($v in '313', '312', '314', '311') {
        $exe = Join-Path $env:LOCALAPPDATA "Programs\Python\Python$v\python.exe"
        if (Test-Path $exe) { return $exe }
    }
    return $null
}

$venvPy = Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPy)) {
    $py = Find-Python
    if (-not $py) {
        Say "Python (3.10 oder neuer) wurde nicht gefunden." "Python 3.10+ was not found."
        if ((Has-Winget) -and (Ask "Python 3.13 jetzt mit winget installieren? / Install Python 3.13 now with winget?")) {
            winget install -e --id Python.Python.3.13 --scope user --accept-package-agreements --accept-source-agreements
            $py = Find-Python
        }
        if (-not $py) {
            Write-Host "Bitte Python von https://www.python.org/downloads/ installieren und das Setup erneut starten." -ForegroundColor Yellow
            Write-Host "Please install Python from https://www.python.org/downloads/ and run the setup again." -ForegroundColor Yellow
            exit 1
        }
    }
    Say "Lege die Python-Umgebung an ($py) ..." "Creating the Python environment ..."
    & $py -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "venv fehlgeschlagen / venv failed" }
}

Say "Installiere die Python-Pakete (einmalig, einige Minuten) ..." "Installing Python packages (one time, a few minutes) ..."
& $venvPy -m pip install --disable-pip-version-check -q --upgrade pip
& $venvPy -m pip install --disable-pip-version-check -r requirements-windows.txt
if ($LASTEXITCODE -ne 0) { throw "pip install fehlgeschlagen / failed" }

# ------------------------------------------------------------------ Ollama
$ollama = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
if (-not (Test-Path $ollama) -and -not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    Say "Ollama (lokale Sprachmodelle) ist nicht installiert." "Ollama (local language models) is not installed."
    if ((Has-Winget) -and (Ask "Ollama jetzt mit winget installieren? / Install Ollama now with winget?")) {
        winget install -e --id Ollama.Ollama --accept-package-agreements --accept-source-agreements
    } else {
        Write-Host "Ohne Ollama funktioniert nur der Modus Wortgetreu. Download: https://ollama.com/download" -ForegroundColor Yellow
    }
}

# ------------------------------------------------------------------ Modelle, Einstellungen, Verknuepfungen
$installArgs = @('install.py')
if ($NoTest) { $installArgs += '--kein-test' }
& $venvPy @installArgs
if ($LASTEXITCODE -ne 0) { throw "install.py fehlgeschlagen / failed" }

if (-not $NoStart -and (Ask "Diktiertool jetzt starten? / Start the dictation tool now?")) {
    Start-Process explorer.exe (Join-Path $Root 'Diktiertool.lnk')
}
