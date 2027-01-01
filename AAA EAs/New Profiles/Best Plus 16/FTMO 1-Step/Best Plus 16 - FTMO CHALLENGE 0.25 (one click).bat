@echo off
setlocal
title Calyx - Best Plus 16 - FTMO 1-Step Challenge 0.25 (one click)
echo.
echo  BEST PLUS 16 - FTMO 1-STEP CHALLENGE - 18 EAs, challenge risk 0.25%% (Enter); weekend flat ON, news guard OFF, minimum lot up to 3x (owner 2026-12-31)
echo  Rules found by the 2026-12-30 search: open risk 2.5%%, daily reserve 2.5%%, no 7 entries / 3 losers limit. Only question: risk %% per trade.
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Firm Best Plus 16\Ready-BestPlus16-FTMO.ps1" -Phase Challenge -MinLot 3 %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
