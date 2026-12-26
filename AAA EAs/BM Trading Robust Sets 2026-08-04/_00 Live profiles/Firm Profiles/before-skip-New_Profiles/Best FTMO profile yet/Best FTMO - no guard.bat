@echo off
setlocal
title Best FTMO profile yet - no guard
echo.
echo  BEST FTMO PROFILE YET - 12 EAs, NO GUARD (no prop-firm limits, no shared daily stop). Use on a normal / personal account.
echo  EAs: Nasdaq 5M, USDJPY London, Gold EMA3, Nasdaq ORB Selective, Gold RSI VWAP, Gold ORB Volume, Nasdaq Overnight Bias, Gold Channel
echo  Breakout, Nasdaq Morning Momentum, USDJPY Gotobi, Nasdaq Efficiency Breakout, Gold Donchian Scalper (replaces 3 Way Gold, 2026-12-21).
echo  Risk is %% of the CURRENT BALANCE per trade on every EA (asked, Enter = 0.5%%) and stacks across open trades.
echo  The installer asks Nasdaq stop, DI filters, weekend flat, no-opposite trades, news guard and each EA (Enter = install),
echo  shows everything, then restarts that MT5 once into a new profile. It never places orders.
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Packages\Best1Step\Install-Portfolio.ps1" %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
