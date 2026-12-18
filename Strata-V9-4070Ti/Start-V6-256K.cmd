@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"
set "PYTHONPATH="
set "PYTHONHOME="
if not exist "runtime\python\python.exe" (
  echo Download Strata-V9-4070Ti-win64.zip from GitHub Releases and extract it first.
  pause
  exit /b 1
)
"runtime\python\python.exe" -B "launch.py" --preset v6 --mode 256k
set "result=%errorlevel%"
if not "%result%"=="0" pause
exit /b %result%
