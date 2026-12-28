@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.." || exit /b 1
set "PYTHONUTF8=1"
set "PYTHON=python"
if exist "%~dp0local_env.bat" call "%~dp0local_env.bat"
if not exist ".venv\Scripts\python.exe" (
    echo Please run install.bat first.
    pause
    exit /b 1
)
.venv\Scripts\python.exe -m industrial_ems serve %*
set "status=%ERRORLEVEL%"
if not "%status%"=="0" echo Command failed with exit code %status%. See docs\faq.md.
pause
exit /b %status%
