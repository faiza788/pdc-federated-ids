@echo off
cd /d "%~dp0"
echo Setting up... this window will close when done. > setup_log.txt
if not exist .venv py -3.11 -m venv .venv >> setup_log.txt 2>&1
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip >> setup_log.txt 2>&1
pip install -r requirements.txt >> setup_log.txt 2>&1
python -c "import torch, flwr, sklearn, psutil; print('TORCH', torch.__version__, 'FLWR', flwr.__version__)" >> setup_log.txt 2>&1
echo SETUP_DONE >> setup_log.txt
