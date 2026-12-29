@echo off
setlocal
title Calyx - Live Profile - Exness (no guard)
echo.
echo  LIVE PROFILE - 13 EAs for a normal Exness account (hedging). DYNAMIC RISK: you type a MIN and a MAX %% per trade (Enter = 1 and 3).
echo  Every trade risks the MAX %% at the account high, stepping down to the MIN %% at 15%% below the high.
echo  Account rules: all open trades together risk at most 9%% of the balance, no new entries after a 6%% closed loss in a day, max 2,500 per trade.
echo  EAs: Nasdaq Efficiency Breakout, USDJPY Breakout NYC, NQ Premarket Box A1 + B2, Nasdaq Overnight Bias ORB, USDJPY London, USDJPY Gotobi,
echo  Gold Channel Breakout, Nasdaq Relative Strength, Gold Donchian Scalper, Gold EMA3, DAX 5am Box, Nasdaq 5M (DI ON).
echo  Weekend / holiday flat ON, news guard OFF, no-opposite OFF (as simulated). HIGH RISK: the simulation fell up to 45%% from a high. Not financial advice.
echo  Before you continue: MT5 open and logged in on the Exness account, Algo Trading OFF. MT5 restarts into a new profile.
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Packages\Live13\Install-Portfolio.ps1" -WeekendFlat ON -NewsGuard OFF -NoOpposite OFF -NasdaqStopVersion NEW -NasdaqDIFilter ON -UsdJpyDIFilter ON %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
