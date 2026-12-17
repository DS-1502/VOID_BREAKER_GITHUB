@echo off
setlocal
cd /d "%~dp0"
if exist .venv\Scripts\activate.bat call .venv\Scripts\activate.bat
python -m pytest -q
if errorlevel 1 (echo Tests failed. Install pytest with: python -m pip install pytest.& pause & exit /b 1)
python -m compileall -q game main.py
if errorlevel 1 (echo Python compilation failed.& pause & exit /b 1)
echo All automated checks passed.
pause
