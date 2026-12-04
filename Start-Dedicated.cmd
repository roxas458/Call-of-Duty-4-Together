@echo off
setlocal
cd /d "%~dp0"
py -3 dedicated_server.py --config dedicated.example.json
if errorlevel 1 (
  echo Server failed. Check Python 3.10+ and the local configuration.
  pause
)
