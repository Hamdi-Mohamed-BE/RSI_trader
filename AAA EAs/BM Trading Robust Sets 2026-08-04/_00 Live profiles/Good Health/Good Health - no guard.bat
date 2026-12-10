@echo off
setlocal
title Calyx - Good Health (no guard)
echo.
echo  GOOD HEALTH - up to 31 EAs rated "good" on the Strategy Health board (2026-12-09). NO GUARD: no prop limits; risk is per trade per EA and stacks across open trades. It never places orders.
echo  The installer asks the RISK PER TRADE (Enter = 0.25%%, the FTMO Good Health simulation pick for 31 EAs), then EACH EA (Enter = install).
echo  Skip EAs without questions: -SkipEAs sell-nasdaq-15min,noise-area-paper
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0No guard\Install-Portfolio.ps1" %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
