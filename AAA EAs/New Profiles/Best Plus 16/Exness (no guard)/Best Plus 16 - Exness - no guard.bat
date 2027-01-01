@echo off
setlocal
title Calyx - Best Plus 16 - Exness (no guard)
echo.
echo  BEST PLUS 16 - NO GUARD (for a normal broker account, e.g. Exness demo). 18 charts, every EA risks the %% you type of the CURRENT balance (Enter = 0.25%%, same as the FTMO one-click challenge).
echo  Only EAs with 30R+ on FTMO prices 2022-26 (2026-12-30): Nasdaq 5M (EMA120 trail, skip while holding, DI asked), USDJPY London, Gold EMA3,
echo  Nasdaq Overnight Bias ORB, Gold Channel Breakout, Nasdaq Morning Momentum, USDJPY Gotobi, Nasdaq Efficiency Breakout, Gold Donchian Scalper,
echo  Gold NightFollow B, Gold Range Breakout, NQ Premarket Box A1 + B2, Nasdaq Noise Band, Nasdaq Relative Strength (needs US500 in Market Watch),
echo  BTC Prior Day Breakout (long only, buy stop at yesterday's high), USDJPY Breakout NYC + USDJPY Breakout Daily (merged range EA, 2 charts).
echo  Same settings as the simulation: weekend / holiday flat ON, news guard OFF, no-opposite OFF. No prop limits, no daily stop: every EA always trades.
echo  Before you continue: MT5 open and logged in on the Exness account (hedging), Algo Trading OFF. MT5 restarts into a new profile with Algo Trading OFF.
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Packages\BestPlus16\Install-Portfolio.ps1" -WeekendFlat ON -NewsGuard OFF -NoOpposite OFF %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
