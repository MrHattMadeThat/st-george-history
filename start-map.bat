@echo off
rem Serves St. George History on http://localhost:5661 and opens it. Close this window to stop it.
cd /d "%~dp0web"
start "" http://localhost:5661/
python -m http.server 5661 --bind 127.0.0.1 || py -m http.server 5661 --bind 127.0.0.1
pause
