@echo off
rem QET_Library: maintains the QElectroTech element library used by QET_Automation.
rem   qetlib plc <spec.yaml> [...]   build, check, install and register the PLC element(s)
rem   qetlib plc all                  every spec under specs\plc\
rem   qetlib plc --dry-run <spec>     build and check only, write nothing
rem   qetlib io <spec.yaml>|all       the same for I/O cards, breakout boards, cables (specs\io\)
rem   qetlib drive <spec.yaml>|all    the same for drives (specs\drive\)
rem   qetlib test                     run the test suite
setlocal
cd /d "%~dp0"
if "%1"=="" goto help
if /i "%1"=="plc"  (python -m qetlibrary.cli %* & goto end)
if /i "%1"=="io"   (python -m qetlibrary.cli %* & goto end)
if /i "%1"=="drive" (python -m qetlibrary.cli %* & goto end)
if /i "%1"=="test" (python -m pytest -q & goto end)
:help
echo usage: qetlib plc^|io^|drive ^<spec.yaml^>^|all [--dry-run] [--config path]
echo        qetlib test
:end
endlocal
