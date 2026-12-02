@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat
python run_experiments.py > experiments_log.txt 2>&1
