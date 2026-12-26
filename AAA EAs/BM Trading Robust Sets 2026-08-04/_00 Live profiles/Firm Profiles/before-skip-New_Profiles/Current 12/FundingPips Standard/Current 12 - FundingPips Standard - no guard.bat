@echo off
setlocal
title Calyx - Current 12 - FundingPips 2-Step Standard (no guard)
echo.
echo  Current 12 - FundingPips 2-Step Standard - NO GUARD (no prop limits; the firm can breach the account)
echo  Weekend flat ON, no-opposite ON, news guard = this firm's funded rule. Risk asked (%% of the current balance).
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Packages\Best1Step\Install-Portfolio.ps1" -WeekendFlat ON -NewsGuard 5 -NoOpposite ON %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
