@echo off
rem Rebuilds the profile book PDF and refreshes the reviewer folder (see book.json). Read-only for MT5: no terminal or account is touched.
cd /d "%~dp0"
uv run --with reportlab --with matplotlib --with numpy python build_book.py || goto :fail
uv run python make_audit.py || goto :fail
echo.
echo Done. PDF: out\  Reviewer folder: see book.json audit_dir
pause
exit /b 0
:fail
echo FAILED - see the message above.
pause
exit /b 1
