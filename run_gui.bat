@echo off
cd /d "%~dp0"
py -3 sender\app.py
if errorlevel 1 python sender\app.py

