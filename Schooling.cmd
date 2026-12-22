@echo off
python -X utf8 "%~dp0FishLab\play.py" --school
if errorlevel 1 pause
