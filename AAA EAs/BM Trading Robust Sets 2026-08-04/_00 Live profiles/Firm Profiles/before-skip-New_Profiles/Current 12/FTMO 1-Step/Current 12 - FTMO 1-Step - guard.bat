@echo off
setlocal
title Calyx - Current 12 - FTMO 1-Step (guard)
echo.
echo  Current 12 - FTMO 1-Step - GUARDED
echo  FTMO 1-Step: 10%% target, 3%% daily, 10%% max loss trailing the highest end-of-day balance, best day <= 50%%. Funded: news +-2 min and no holding through breaks > 2 h (weekend flat ON).
echo  The installer asks the phase and applies that phase's firm limits + simulated guard rules. Risk asked (Enter = 0.5%% per EA).
echo.
"%~dp0..\..\Best FTMO profile yet\Best FTMO - guard (Challenge or Funded).bat" %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
