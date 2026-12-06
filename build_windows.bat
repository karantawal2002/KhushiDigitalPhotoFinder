@echo off
setlocal
cd /d "%~dp0"
py -3.11 -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean --onedir --windowed --name KhushiDigitalPhotoFinder --icon assets\khushi_digital_logo.ico --add-data "assets;assets" app.py
where iscc >nul 2>nul
if errorlevel 1 (
  echo Inno Setup not found. Install Inno Setup 6, then run this file again.
  pause
  exit /b 1
)
iscc installer.iss
 echo Build complete. Installer is in Output\KhushiDigitalSetup-v3.exe
pause
