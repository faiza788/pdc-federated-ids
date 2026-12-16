@echo off
cd /d "%~dp0"
set FLWR_TELEMETRY_ENABLED=0
call .venv\Scripts\activate.bat
python run_experiments.py > experiments_log.txt 2>&1
