@echo off
setlocal
title Calyx - Profile B - The5ers High Stakes (guard)
echo.
echo  Profile B - The5ers High Stakes - GUARDED
echo  The5ers High Stakes $100k: 10%% / 5%%, 3 profitable days (>= 0.5%%), 4%% daily (higher of balance / equity, server time), 8%% max loss (static assumed, asked). News +-2 min in every phase. Funded payout cap $4,000 shown on their page (asked).
echo  The installer asks the phase and applies that phase's firm limits + simulated guard rules. Risk asked (Enter = 0.5%% per EA).
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Firm Profile B\1-Step\Install-ProfileB-Firms.ps1" -Interactive -Firm T5_HS %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
