@echo off
setlocal
title Calyx - Steady 12 - FTMO 1-Step Challenge (one click)
echo.
echo  STEADY 12 - FTMO 1-STEP CHALLENGE - 14 EAs, best guard for the challenge rules
echo  Challenge rules: weekend holding and news allowed by FTMO; weekend flat kept ON (it passed more in the tests), news guard OFF.
echo  Only question: risk per trade (Enter = 0.5 of the current balance). Balance, account state and risk per EA are read from MT5 and shown before you confirm.
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Firm Steady 12\Ready-Steady-FTMO.ps1" -Phase Challenge %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
