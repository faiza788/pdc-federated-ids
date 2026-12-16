@echo off
cd /d "%~dp0"
set FLWR_TELEMETRY_ENABLED=0
call .venv\Scripts\activate.bat
if exist data rmdir /s /q data
python src/generate_data.py --clients 2 --non_iid 0.0
set /p SERVER=Enter the server laptop IP (for example 192.168.1.5): 
set /p CID=Enter client number (0 on laptop 2, 1 on laptop 3): 
python src/fl_client.py --client_id %CID% --server %SERVER%:8080
pause
