@echo off
setlocal
title Calyx - Aggressive Top EAs - FTMO 2-Step (guard)
echo.
echo  Aggressive Top EAs - FTMO 2-Step - GUARDED
echo  FTMO 2-Step: 10%% / 5%% targets, 4 trading days per phase, 5%% daily from the Prague-midnight balance, 10%% static max loss. Funded: news +-2 min, no holding through breaks > 2 h.
echo  The installer asks the phase and applies that phase's firm limits + simulated guard rules. Risk asked (Enter = 0.5%% per EA).
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Firm Aggressive\1-Step\Install-Aggressive-Firms.ps1" -Interactive -Firm FTMO_2S %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
