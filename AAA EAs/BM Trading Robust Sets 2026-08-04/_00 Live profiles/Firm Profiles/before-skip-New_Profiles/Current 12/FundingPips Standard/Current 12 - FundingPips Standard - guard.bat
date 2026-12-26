@echo off
setlocal
title Calyx - Current 12 - FundingPips 2-Step Standard (guard)
echo.
echo  Current 12 - FundingPips 2-Step Standard - GUARDED
echo  FundingPips Standard: 8%% / 5%%, 3 trading days, 5%% daily from the higher of day-start balance / equity, 10%% static. Master: trades are AUTO-CLOSED daily unless the Swing add-on is bought; news +-5 min. VPS NOT permitted (FundingPips email 2026-12-24): run the EAs on your own PC. Swing add-on = +10%% of the price, $10 / lot on FX and metals, leverage 1:5 on metals and indices (not in the simulation).
echo  The installer asks the phase and applies that phase's firm limits + simulated guard rules. Risk asked (Enter = 0.5%% per EA).
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Firm Current 12\1-Step\Install-Current12-Firms.ps1" -Interactive -Firm FP_STD %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
