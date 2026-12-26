@echo off
setlocal
title Calyx - Best Plus 16 - Exness (no guard)
echo.
echo  BEST PLUS 16 - NO GUARD (for a normal broker account, e.g. Exness demo). 16 charts, every EA risks the %% you type of the CURRENT balance (Enter = 0.5%%).
echo  EAs: Nasdaq 5M (EMA120 trail, skip while holding, DI asked), USDJPY London, Gold EMA3, US100 Selective ORB V3, Gold RSI VWAP, Gold ORB Volume Profile,
echo  Nasdaq Overnight Bias ORB, Gold Channel Breakout, Nasdaq Morning Momentum, USDJPY Gotobi, Nasdaq Efficiency Breakout, Gold Donchian Scalper,
echo  NQ Premarket Box B2, BTC Channel Breakout (weekdays only), USDJPY Breakout NYC + USDJPY Breakout Daily (merged range EA, 2 charts).
echo  Same settings as the simulation: weekend / holiday flat ON, news guard OFF, no-opposite OFF. No prop limits, no daily stop: every EA always trades.
echo  Before you continue: MT5 open and logged in on the Exness account (hedging), Algo Trading OFF. MT5 restarts into a new profile with Algo Trading OFF.
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Packages\BestPlus16\Install-Portfolio.ps1" -WeekendFlat ON -NewsGuard OFF -NoOpposite OFF %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
