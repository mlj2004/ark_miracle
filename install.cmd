@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto deps
where py >nul 2>&1
if errorlevel 1 goto fallback
py -3.12 -m venv .venv
if not errorlevel 1 goto deps
:fallback
python -c "import sys;assert sys.version_info[:2]==(3,12) and sys.maxsize>2**32"
if errorlevel 1 goto failed
python -m venv .venv
if errorlevel 1 goto failed
:deps
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto failed
echo Ready. Run start.cmd.
pause
exit /b 0
:failed
echo Installation failed. Check Python 3.12 x64 and the output above.
pause
exit /b 1
