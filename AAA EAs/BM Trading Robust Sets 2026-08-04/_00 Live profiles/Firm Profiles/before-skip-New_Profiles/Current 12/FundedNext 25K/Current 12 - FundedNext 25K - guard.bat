@echo off
setlocal
title Calyx - Current 12 - FundedNext Stellar 2-Step 25K (guard)
echo.
echo  Current 12 - FundedNext Stellar 2-Step 25K - GUARDED
echo  FundedNext Stellar 2-Step $25k: 8%% / 5%%, 5 trading days, 5%% daily, 10%% static. EAs only below $50k with the paid EA add-on; one account per strategy (no identical trades across FundedNext accounts).
echo  The installer asks the phase and applies that phase's firm limits + simulated guard rules. Risk asked (Enter = 0.5%% per EA).
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Firm Current 12\1-Step\Install-Current12-Firms.ps1" -Interactive -Firm FN_2S25 %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
