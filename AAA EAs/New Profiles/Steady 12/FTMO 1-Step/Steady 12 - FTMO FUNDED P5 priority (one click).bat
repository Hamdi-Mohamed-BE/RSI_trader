@echo off
setlocal
title Calyx - Steady 12 - FTMO 1-Step Funded P5 priority (one click)
echo.
echo  STEADY 12 - FTMO 1-STEP FUNDED - 14 EAs, best guard for the funded rules + P5 PRIORITY CLOSE
echo  Funded rules: flat before weekends / breaks over 2 h, no trades 2 min around high-impact news: weekend flat ON + news guard +-2 min.
echo  P5 PRIORITY CLOSE (3 EAs only): a Morning Momentum, Overnight Bias ORB or NEB signal with no room closes OTHER EA trades at +0.5R or more profit.
echo  The other 11 EAs never close anything. Worse in the 2020-2021 test (funded lost 91% vs 37%); your choice.
echo  Only question: risk per trade (Enter = 0.5 of the current balance). Balance, account state and risk per EA are read from MT5 and shown before you confirm.
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Firm Steady 12\Ready-Steady-FTMO.ps1" -Phase Funded -Priority %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
