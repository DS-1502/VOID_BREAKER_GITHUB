@echo off
setlocal
cd /d "%~dp0"
py -m venv .venv
if errorlevel 1 (
  echo Could not create the virtual environment. Install Python and enable the py launcher.
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
if errorlevel 1 (echo pip upgrade failed.& pause & exit /b 1)
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed. Check the Python version and internet connection.
  pause
  exit /b 1
)
echo.
echo VOID BREAKER setup completed.
echo Run launch_game.bat to play.
pause
