@echo off
setlocal
cd /d "%~dp0"

set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"

echo [1/7] Dependencias...
"%PY%" -m pip install -U pip pyinstaller
"%PY%" -m pip install -r requirements.txt

echo [2/7] Executavel do aplicativo...
"%PY%" -m PyInstaller --clean --noconfirm --onefile --windowed --name "OpenTube MP3" --add-data "icon.ico;." main.py

echo [3/7] FFmpeg incorporado...
powershell -ExecutionPolicy Bypass -File Windows\baixar_ffmpeg.ps1

echo [4/7] MSI + EXE moderno (WiX/WPF)...
powershell -ExecutionPolicy Bypass -File Windows\ModernInstaller\build.ps1

echo [5/7] Instalador Inno Setup...
set "ISCC=C:\Users\ronne\AppData\Local\Programs\Inno Setup 7\ISCC.exe"
if exist "%ISCC%" (
    pushd "%~dp0Installer"
    "%ISCC%" "setup.iss"
    popd
) else (
    echo Inno Setup nao encontrado - pulando.
)

echo [6/7] Pacote .deb...
"%PY%" Linux\build_deb.py

echo [7/7] Codigo-fonte para .rpm...
"%PY%" Linux\rpm\build_rpm_source.py

echo.
echo AppImage e Flatpak precisam ser compilados em Linux:
echo   bash Linux/appimage/build_appimage.sh
echo   bash Linux/flatpak/build_flatpak.sh
echo.
echo Resultados em Installer\output
pause
