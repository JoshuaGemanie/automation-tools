# Run once after installing the plugin (and again if the Python packages change):
#   powershell -ExecutionPolicy Bypass -File setup.ps1
# Makes the venv the delta and atlantis MCP servers run in. Needs Python 3.11+ on PATH.
$venv = Join-Path $env:LOCALAPPDATA "automation-tools\venv"
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if (-not $?) { Write-Error "Python 3.11 or newer must be on PATH (python --version)."; exit 1 }
if (-not (Test-Path "$venv\Scripts\python.exe")) { python -m venv $venv }
& "$venv\Scripts\python.exe" -m pip install --upgrade --timeout 120 --retries 10 "mcp>=2.3,<2.4" "pymodbus>=3.16,<4" Pillow pywinauto pywin32 openpyxl pymupdf lxml pyyaml psutil pytest pytest-asyncio
if (-not $?) { Write-Error "pip failed (network?). Run setup.ps1 again."; exit 1 }
Write-Host "Done. Restart Claude so the delta and atlantis servers start."
