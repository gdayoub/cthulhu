@echo off
setlocal
cd /d "%~dp0"
set "CTHULHU_PY=%LOCALAPPDATA%\CTHULHU\stadium-venv\Scripts\python.exe"
if exist ".venv\Scripts\python.exe" set "CTHULHU_PY=%CD%\.venv\Scripts\python.exe"
if not exist "%CTHULHU_PY%" (
    echo Set up the Python environment using the commands in README.md.
    exit /b 1
)
"%CTHULHU_PY%" -B -m cthulhu.presenter %*
