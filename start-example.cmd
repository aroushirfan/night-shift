@echo off
rem Shows the saved night. Needs no internet, key or database.
cd /d "%~dp0"
set NIGHTSHIFT_DEMO=1
start "" http://localhost:4330
".venv\Scripts\python.exe" -m nightshift.app
pause
