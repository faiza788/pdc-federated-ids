@echo off
cd /d "%~dp0"
set FLWR_TELEMETRY_ENABLED=0
call .venv\Scripts\activate.bat
if exist data rmdir /s /q data
python src/generate_data.py --clients 2 --non_iid 0.0
echo.
echo Your IP address (give this to the client laptops). With Tailscale, use the 100.x.x.x address:
ipconfig | findstr /i "IPv4"
echo.
set COMP=fp32
set /p COMP=Compression: fp32 (none, paper baseline), fp16 or int8 (our improvement). Press Enter for fp32: 
python src/fl_server_eval.py --rounds 10 --clients 2 --tag network_%COMP% --compress %COMP%
pause
