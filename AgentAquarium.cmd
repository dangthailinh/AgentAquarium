@echo off
python -X utf8 "%~dp0FishLab\Native\aquarium.py" %*
if errorlevel 1 pause
