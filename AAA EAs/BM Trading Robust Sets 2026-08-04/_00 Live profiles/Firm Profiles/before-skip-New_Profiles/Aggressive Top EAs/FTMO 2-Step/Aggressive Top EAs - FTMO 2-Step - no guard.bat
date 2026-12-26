@echo off
setlocal
title Calyx - Aggressive Top EAs - FTMO 2-Step (no guard)
echo.
echo  Aggressive Top EAs - FTMO 2-Step - NO GUARD (no prop limits; the firm can breach the account)
echo  Weekend flat ON, no-opposite ON, news guard = this firm's funded rule. Risk asked (%% of the current balance).
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Packages\Aggressive\Install-Portfolio.ps1" -WeekendFlat ON -NewsGuard 2 -NoOpposite ON %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
