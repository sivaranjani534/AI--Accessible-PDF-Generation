@echo off
REM ==========================================================
REM  Run script for AI-Empowered Accessible PDF Generation
REM  Use this every time you want to start the app.
REM  Run setup.bat first if you haven't already.
REM ==========================================================

if not exist venv (
    echo.
    echo ERROR: venv folder not found. Run setup.bat first.
    pause
    exit /b 1
)

call venv\Scripts\activate.bat

python -c "import flask" 2>nul
if errorlevel 1 (
    echo.
    echo ERROR: Flask is not installed in this venv.
    echo Run setup.bat first to install dependencies.
    pause
    exit /b 1
)

echo.
echo Starting the app at http://127.0.0.1:5000  (press CTRL+C to stop)
echo.
cd app
python app.py
pause
