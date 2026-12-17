@echo off
cd /d "%~dp0"
py -3 sender\web_app.py
if errorlevel 1 python sender\web_app.py

