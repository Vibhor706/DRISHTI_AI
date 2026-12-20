@echo off
cd /d "%~dp0"
echo Confirm permission and retention rules before opening any footage.
echo Review the YOLOX release and licence in README.md before downloading.
pause
".venv\Scripts\python.exe" get_model.py
pause
