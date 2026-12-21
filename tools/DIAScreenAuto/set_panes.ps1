# Switch DIAScreen 1.9 panes on/off with DIAScreen closed (DOPSoft.ini <Name>Pane=0/1; DIAScreen rewrites the file on
# exit, so edit it only while DIAScreen is not running). Old copy kept as DOPSoft.ini.bak.
#   powershell -ExecutionPolicy Bypass -File set_panes.ps1 -Off Project,Property
#   powershell -ExecutionPolicy Bypass -File set_panes.ps1 -On Project,Property
param([string[]]$On = @(), [string[]]$Off = @())
$ErrorActionPreference = 'Stop'
$ini = 'C:\ProgramData\Delta Industrial Automation\DIAStudio\DIAScreen 1.9\DOPSoft.ini'
if (Get-Process DIAScreen -ErrorAction SilentlyContinue) { throw 'DIAScreen is running: close it first.' }
$On = $On -split ',' | Where-Object { $_ }      # -File passes "A,B" as one string
$Off = $Off -split ',' | Where-Object { $_ }
$text = Get-Content $ini -Raw
$new = $text
foreach ($n in $On)  { $new = $new -replace "(?m)^${n}Pane=\d", "${n}Pane=1" }
foreach ($n in $Off) { $new = $new -replace "(?m)^${n}Pane=\d", "${n}Pane=0" }
Copy-Item $ini "$ini.bak" -Force
Set-Content $ini $new -NoNewline -Encoding Default
Get-Content $ini | Where-Object { $_ -match '^(Project|Property|Output|Preview)Pane=' }
