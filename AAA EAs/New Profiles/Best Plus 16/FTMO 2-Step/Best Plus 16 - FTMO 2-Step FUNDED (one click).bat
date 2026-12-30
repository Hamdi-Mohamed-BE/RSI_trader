@echo off
setlocal
title Calyx - Best Plus 16 - FTMO 2-Step FUNDED (one click)
echo.
echo  BEST PLUS 16 - FTMO 2-STEP FUNDED - 18 EAs, risk 0.25%% (Enter); weekend flat ON
echo  Rules from the 2026-12-30 2-Step search: per symbol 3x risk (Nasdaq 2%%), close all at the target in the challenge phases. Only question: risk %% per trade.
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Firm Best Plus 16\Ready-BestPlus16-FTMO2S.ps1" -Phase Funded %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
