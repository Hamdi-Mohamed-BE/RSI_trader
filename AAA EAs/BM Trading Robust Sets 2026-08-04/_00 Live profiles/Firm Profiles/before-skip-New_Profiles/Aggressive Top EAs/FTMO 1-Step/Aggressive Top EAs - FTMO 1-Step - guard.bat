@echo off
setlocal
title Calyx - Aggressive Top EAs - FTMO 1-Step (guard)
echo.
echo  Aggressive Top EAs - FTMO 1-Step - GUARDED
echo  FTMO 1-Step: 10%% target, 3%% daily, 10%% max loss trailing the highest end-of-day balance, best day <= 50%%. Funded: news +-2 min and no holding through breaks > 2 h (weekend flat ON).
echo  The installer asks the phase and applies that phase's firm limits + simulated guard rules. Risk asked (Enter = 0.5%% per EA).
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Firm Aggressive\1-Step\Install-Aggressive-Firms.ps1" -Interactive -Firm FTMO_1S %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
