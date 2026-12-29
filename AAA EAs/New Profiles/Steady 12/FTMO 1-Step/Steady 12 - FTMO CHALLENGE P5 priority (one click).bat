@echo off
setlocal
title Calyx - Steady 12 - FTMO 1-Step Challenge P5 priority (one click)
echo.
echo  STEADY 12 - FTMO 1-STEP CHALLENGE - 14 EAs, best guard for the challenge rules + P5 PRIORITY CLOSE
echo  Challenge rules: weekend holding and news allowed by FTMO; weekend flat kept ON (it passed more in the tests), news guard OFF.
echo  P5 PRIORITY CLOSE (3 EAs only): a Morning Momentum, Overnight Bias ORB or NEB signal with no room closes OTHER EA trades at +0.5R or more profit.
echo  The other 11 EAs never close anything. Worse in the 2020-2021 test (funded lost 91% vs 37%); your choice.
echo  Only question: risk per trade (Enter = 0.5 of the current balance). Balance, account state and risk per EA are read from MT5 and shown before you confirm.
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Firm Steady 12\Ready-Steady-FTMO.ps1" -Phase Challenge -Priority %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
