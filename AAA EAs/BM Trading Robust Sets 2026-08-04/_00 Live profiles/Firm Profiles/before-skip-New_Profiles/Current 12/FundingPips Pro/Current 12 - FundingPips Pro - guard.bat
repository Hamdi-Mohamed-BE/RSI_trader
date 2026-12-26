@echo off
setlocal
title Calyx - Current 12 - FundingPips 2-Step Pro (guard)
echo.
echo  Current 12 - FundingPips 2-Step Pro - GUARDED
echo  FundingPips Pro: 6%% / 6%%, 3%% daily (higher of balance / equity), 6%% static. Master: Swing add-on needed to hold overnight (+10%% of the price, $10 / lot FX and metals, leverage 1:5); news +-5 min. VPS NOT permitted (email 2026-12-24): own PC only.
echo  The installer asks the phase and applies that phase's firm limits + simulated guard rules. Risk asked (Enter = 0.5%% per EA).
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Firm Current 12\1-Step\Install-Current12-Firms.ps1" -Interactive -Firm FP_PRO %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
