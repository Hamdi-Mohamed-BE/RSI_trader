@echo off
setlocal
title Best FTMO profile yet - FTMO 1-Step guard
echo.
echo  BEST FTMO PROFILE YET - 12 EAs with the FTMO 1-Step guard (+10%% target, 3%% daily loss, 10%% trailing max loss, best day 50%%).
echo  It asks: Challenge or Funded, then the risk per trade (Enter = 0.5%%), and applies the best rules for that phase:
echo    Challenge: news trading allowed (news guard OFF), weekend / holiday flat ON.
echo    Funded:    news guard +-2 min, weekend / holiday flat ON (FTMO funded rule).
echo  Before you continue: MT5 open and logged in on the FTMO account, Algo Trading OFF. MT5 restarts into a new profile with Algo Trading OFF.
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install-Guarded.ps1" %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
