@echo off
echo Installing required dependencies...
pip install -r requirements.txt

echo.
echo Starting HTTP Proxy GUI...
python proxy_gui.py

pause
