@echo off
rem 2026-12-24: opens the guard's blocked / shrunk entry log (one CSV per MT5 login) written by every guarded Calyx EA on this PC / VPS.
set "LOGDIR=%APPDATA%\MetaQuotes\Terminal\Common\Files\Calyx Blocked Entries"
if not exist "%LOGDIR%" (
  echo No blocked entries logged yet on this PC.
  echo Folder: %LOGDIR%
  pause
  exit /b 0
)
for /f "delims=" %%F in ('dir /b /o-d "%LOGDIR%\*.csv" 2^>nul') do (
  echo Opening %LOGDIR%\%%F
  start "" "%LOGDIR%\%%F"
  goto :folder
)
:folder
start "" explorer "%LOGDIR%"
