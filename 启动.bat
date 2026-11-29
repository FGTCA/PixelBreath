@echo off
rem Development launcher: runs the app from source. (Users install the Setup.exe instead.)
chcp 65001 >nul
cd /d "%~dp0"
set PY=%~dp0.venv\Scripts\python.exe
if not exist "%PY%" set PY=%~dp0build_env\Scripts\python.exe
if not exist "%PY%" set PY=python
"%PY%" app\main.py %*
pause
