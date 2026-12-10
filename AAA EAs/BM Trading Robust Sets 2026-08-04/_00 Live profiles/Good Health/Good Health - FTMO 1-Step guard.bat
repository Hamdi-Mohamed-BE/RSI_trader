@echo off
setlocal
title Calyx - Good Health (FTMO 1-Step guard)
echo.
echo  GOOD HEALTH - up to 31 EAs rated "good" on the Strategy Health board (2026-12-09). FTMO 1-Step guard: +10%% target, 3%% daily, 10%% trailing max loss, best day at most 50%%. MT5 open, Algo Trading OFF, hedging account.
echo  The installer asks the RISK PER TRADE (Enter = 0.25%%, the FTMO Good Health simulation pick for 31 EAs), then EACH EA (Enter = install).
echo  Skip EAs without questions: -SkipEAs sell-nasdaq-15min,noise-area-paper
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp01-Step\Install-GoodHealth-1Step.ps1" -Interactive %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
