@echo off
setlocal
title Calyx - BEST PLUS 16 - FTMO 1-STEP CHALLENGE FASTER
echo.
echo  BEST PLUS 16 - FTMO 1-STEP CHALLENGE FASTER - 18 EAs, same guard rules as the normal one-click BAT
echo  Shows the tested stats for each risk and asks which one to use.
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Firm Best Plus 16\Faster-Menu.ps1" -Step 1 -Phase Challenge %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
