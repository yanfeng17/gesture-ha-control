@echo off
echo ===================================================
echo       Gesture HA Control - Starter
echo ===================================================

echo [1/2] Checking dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b %errorlevel%
)

echo.
echo [2/2] Starting Application...
echo Please ensure no other service is using port 5000 or 8501.
echo.

python -m streamlit run app.py
pause
