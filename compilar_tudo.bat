@echo off
setlocal
cd /d "%~dp0"

rem Pause somente quando executado por duplo clique (console interativo).
set "PAUSE_AT_END=1"
echo %CMDCMDLINE% | findstr /i /c:"/c" >nul && set "PAUSE_AT_END=0"
if /i "%~1"=="--no-pause" set "PAUSE_AT_END=0"

rem Prefere o launcher "py" (evita o stub da Microsoft Store do "python").
set "PY="
for /f "usebackq delims=" %%i in (`py -3 -c "import sys;print(sys.executable)" 2^>nul`) do set "PY=%%i"
if not defined PY (
  for /f "usebackq delims=" %%i in (`python -c "import sys;print(sys.executable)" 2^>nul`) do set "PY=%%i"
)
if not defined PY (
  echo [ERRO] Python nao encontrado. Instale com: winget install Python.Python.3.12
  goto :falha
)
if exist ".venv\Scripts\python.exe" set "PY=%CD%\.venv\Scripts\python.exe"
echo Usando Python: %PY%

echo [1/7] Dependencias...
"%PY%" -m pip install -U pip pyinstaller || goto :falha
"%PY%" -m pip install -r requirements.txt || goto :falha

echo [2/7] Executavel do aplicativo...
"%PY%" -m PyInstaller --clean --noconfirm --onefile --windowed --name "OpenTube MP3" --add-data "icon.ico;." main.py || goto :falha
if not exist "dist\OpenTube MP3.exe" goto :falha

echo [3/7] FFmpeg incorporado...
powershell -ExecutionPolicy Bypass -File Windows\baixar_ffmpeg.ps1 || goto :falha

echo [4/7] MSI + EXE moderno (WiX/WPF)...
powershell -ExecutionPolicy Bypass -File Windows\ModernInstaller\build.ps1 || goto :falha

echo [5/7] Instalador Inno Setup...
call compilar_instalador.bat --no-pause || goto :falha

echo [6/7] Pacote .deb...
"%PY%" Linux\build_deb.py || goto :falha

echo [7/7] Codigo-fonte para .rpm...
"%PY%" Linux\rpm\build_rpm_source.py || goto :falha

echo.
echo AppImage e Flatpak precisam ser compilados em Linux:
echo   bash Linux/appimage/build_appimage.sh
echo   bash Linux/flatpak/build_flatpak.sh
echo.
echo Resultados em Installer\output
if "%PAUSE_AT_END%"=="1" pause
exit /b 0

:falha
echo.
echo [ERRO] Compilacao interrompida por falha em uma das etapas.
if "%PAUSE_AT_END%"=="1" pause
exit /b 1
