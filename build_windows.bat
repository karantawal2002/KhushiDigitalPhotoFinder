@echo off
echo Building KHUSHI DIGITAL Windows installer...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean --onedir --windowed --name KhushiDigitalPhotoFinder app.py
echo.
echo EXE build finished in dist\KhushiDigitalPhotoFinder
echo For a proper Setup.exe, use the GitHub Actions build workflow included in this package.
pause
