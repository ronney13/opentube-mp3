@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>&1
    if not errorlevel 1 (
        py -3 -m venv .venv
    ) else (
        python -m venv .venv
    )
)

".venv\Scripts\python.exe" -m pip install -U pip pyinstaller
".venv\Scripts\python.exe" -m pip install -r requirements.txt
".venv\Scripts\python.exe" -m PyInstaller --clean --noconfirm --onefile --windowed --name "OpenTube MP3" --add-data "icon.ico;." main.py

echo.
echo Se der certo, o executavel esta em: dist\OpenTube MP3.exe
echo Para gerar o instalador completo (com FFmpeg e atalhos), execute compilar_instalador.bat.
pause
