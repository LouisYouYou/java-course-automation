@echo off
setlocal
chcp 65001 >nul
title JAVA Course Portal - Portable Automation Studio
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
if exist "runtime\python\python.exe" (
  "runtime\python\python.exe" -u "portable_server.py" %*
) else (
  echo [WARN] Embedded Python not found, falling back to system python...
  python -u "portable_server.py" %*
)
if errorlevel 1 (
  echo.
  echo [ERROR] Server exited unexpectedly. Press any key to close...
  pause >nul
)
endlocal
