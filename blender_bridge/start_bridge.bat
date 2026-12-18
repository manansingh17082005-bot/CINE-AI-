@echo off
title CINE AI - Local Blender Bridge
cd /d "%~dp0"
py --version >nul 2>&1
if errorlevel 1 (
  echo Python launcher "py" was not found. Install Python 3.10+ and try again.
  pause
  exit /b 1
)
echo Starting CINE AI local Blender bridge...
echo Keep this window open while rendering.
py server.py
pause
