@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.." || exit /b 1
set "PYTHONUTF8=1"
set "PYTHON=python"
if exist "%~dp0local_env.bat" call "%~dp0local_env.bat"
if exist ".venv\Scripts\python.exe" goto check
"%PYTHON%" -c "import sys; sys.exit(sys.version_info < (3,12))" >nul 2>&1
if not errorlevel 1 goto create
py -3.12 -m venv .venv 2>nul
if not errorlevel 1 goto check
py -3.13 -m venv .venv 2>nul
if not errorlevel 1 goto check
echo Python 3.12 or 3.13 ^(64-bit^) is recommended. See docs\installation.md.
goto failed

:create
"%PYTHON%" -m venv .venv
if errorlevel 1 goto failed

:check
.venv\Scripts\python.exe -c "import sys; sys.exit(sys.version_info < (3,12) or sys.maxsize < 2**32)"
if errorlevel 1 (
    echo This .venv needs 64-bit Python 3.12 or newer. See docs\installation.md.
    goto failed
)
rem Keep temp files and downloads next to the project, not on drive C. Removed when finished.
rem Deep project paths can make pip exceed the Windows path limit, so those use the system temp folder.
if not "%CD:~68,1%"=="" goto install
set "TEMP=%CD%\.venv\tmp"
set "TMP=%TEMP%"
set "PIP_CACHE_DIR=%TEMP%\cache"
if not exist "%TEMP%" mkdir "%TEMP%"
if not exist "%TEMP%" goto failed
:install
for /l %%N in (1,1,3) do (
    echo Installing dependencies - attempt %%N of 3
    .venv\Scripts\python.exe -m pip install --disable-pip-version-check -e ".[dev,pdf]"
    if not errorlevel 1 goto done
)
:failed
echo Install failed. For WinError 3, extract to a shorter path. See docs\faq.md.
pause
exit /b 1

:done
if exist ".venv\tmp" rmdir /s /q ".venv\tmp"
echo Done. Next: verify.bat, then start.bat
pause
exit /b 0
