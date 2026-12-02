@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat
if exist data rmdir /s /q data
python src/generate_data.py --clients 2 --non_iid 0.0
echo.
echo Your IP address (give this to the client laptops):
ipconfig | findstr /i "IPv4"
echo.
python src/fl_server_eval.py --rounds 10 --clients 2 --tag network
pause
