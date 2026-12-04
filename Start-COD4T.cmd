@echo off
setlocal
cd /d "%~dp0"
py -3 launcher.py
if errorlevel 1 (
  echo Launcher failed. Check Python 3.10+ and Tkinter installation.
  pause
)
