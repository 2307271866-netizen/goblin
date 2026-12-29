@echo off
setlocal DisableDelayedExpansion
if not "%~2"=="" (
  echo Please drop only one project folder at a time.
  pause
  exit /b 1
)
if "%~1"=="" (
  powershell.exe -NoLogo -NoProfile -File "%~dp0scripts\install.ps1"
) else (
  powershell.exe -NoLogo -NoProfile -File "%~dp0scripts\install.ps1" -Project "%~f1"
)
set "result=%errorlevel%"
pause
exit /b %result%
