@echo off
setlocal
cd /d "%~dp0"

rem Pause somente quando executado por duplo clique (console interativo).
set "PAUSE_AT_END=1"
echo %CMDCMDLINE% | findstr /i /c:"/c" >nul && set "PAUSE_AT_END=0"
if /i "%~1"=="--no-pause" set "PAUSE_AT_END=0"

if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>&1
  if not errorlevel 1 (
    py -3 -m venv .venv
  ) else (
    python -m venv .venv
  )
  if errorlevel 1 goto :falha
)

".venv\Scripts\python.exe" -m pip install -U pip pyinstaller || goto :falha
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :falha
".venv\Scripts\python.exe" -m PyInstaller --clean --noconfirm --onefile --windowed --name "OpenTube MP3" --add-data "icon.ico;." main.py || goto :falha

echo.
echo Se der certo, o executavel esta em: dist\OpenTube MP3.exe
echo Para gerar o instalador completo (com FFmpeg e atalhos), execute compilar_instalador.bat.
if "%PAUSE_AT_END%"=="1" pause
exit /b 0

:falha
echo.
echo [ERRO] Falha ao gerar o executavel do aplicativo.
if "%PAUSE_AT_END%"=="1" pause
exit /b 1
