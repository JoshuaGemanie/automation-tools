# Reset DIAScreen 1.9's window layout without the mouse (same goal as View > Window > Reset Window Layout).
# DIAScreen keeps dock/toolbar/ribbon layout in HKCU\...\DIAScreen 1.9.0.13\DOPSoft\Settings (DockingManager,
# BasePane-*, MFCToolBar-*, MFCRibbonBar-*); which panes are on is in ProgramData\...\DOPSoft.ini (*Pane=1).
# With DIAScreen closed: back the key up, delete it, switch the main panes on. DIAScreen rebuilds the default layout
# on its next start. Undo: reg import the backup.
# Run from a real terminal (Claude's own shell sees a private copy of HKCU):
#   powershell -ExecutionPolicy Bypass -File reset_layout.ps1
$ErrorActionPreference = 'Stop'
$key = 'HKCU\Software\Delta Industrial Automation\HMI\DIAScreen 1.9.0.13\DOPSoft\Settings'
$ini = 'C:\ProgramData\Delta Industrial Automation\DIAStudio\DIAScreen 1.9\DOPSoft.ini'

if (Get-Process DIAScreen -ErrorAction SilentlyContinue) { throw 'DIAScreen is running: save and close it first (it writes the layout back on exit).' }

if (-not (Test-Path "Registry::HKEY_CURRENT_USER\$($key.Substring(5))")) {
    Write-Host 'no saved layout key (already default)'   # DIAScreen does not always write it back on exit
} else {
    $backup = Join-Path $PSScriptRoot ("layout_backup_{0:yyyyMMdd_HHmmss}.reg" -f (Get-Date))
    reg export $key $backup /y | Out-Null
    if (-not (Test-Path $backup)) { throw "backup failed, nothing deleted: $key" }
    reg delete $key /f | Out-Null
    Write-Host "layout key deleted; backup: $backup"
}

$text = Get-Content $ini -Raw
$new = $text -replace '(?m)^(ProjectPane|OutputPane|PropertyPane|PreviewPane)=0', '$1=1'
if ($new -ne $text) { Copy-Item $ini "$ini.bak" -Force; Set-Content $ini $new -NoNewline -Encoding Default; Write-Host 'DOPSoft.ini: main panes switched on (old copy DOPSoft.ini.bak)' }
Write-Host 'Start DIAScreen: it opens with the default layout.'
