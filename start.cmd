@echo off
rem Opens the control room. Close this window to stop it.
cd /d "%~dp0"
start "" http://localhost:4330
".venv\Scripts\python.exe" -m nightshift.app
pause
