@echo off
REM ==========================================================
REM  Setup script for AI-Empowered Accessible PDF Generation
REM  Run this ONCE, by double-clicking it or running:
REM      setup.bat
REM  from a normal Command Prompt (not PowerShell) inside the
REM  pdf_accessibility folder.
REM ==========================================================

echo.
echo [1/3] Creating virtual environment (venv)...
python -m venv venv
if errorlevel 1 (
    echo.
    echo ERROR: Could not create the virtual environment.
    echo Make sure Python is installed and added to PATH, then try again.
    pause
    exit /b 1
)

echo.
echo [2/3] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo.
    echo ERROR: Could not activate the virtual environment.
    pause
    exit /b 1
)

echo.
echo [3/3] Installing dependencies from requirements.txt...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo ERROR: pip install failed. Scroll up to see the actual error message.
    pause
    exit /b 1
)

echo.
echo [4/4] Checking that everything actually works (WeasyPrint/GTK3 etc.)...
cd app
python check_setup.py
cd ..

echo.
echo ==========================================================
echo  Setup complete! Flask, mammoth, BeautifulSoup and
echo  WeasyPrint are now installed inside venv\.
echo.
echo  If check_setup.py listed anything to fix above, fix that
echo  first (most common: install the GTK3 runtime, then RESTART
echo  this terminal), then run:  cd app  and  python check_setup.py
echo  again to confirm.
echo.
echo  To run the app from now on, use run.bat
echo  (or manually: venv\Scripts\activate.bat  then  cd app  then  python app.py)
echo ==========================================================
pause
