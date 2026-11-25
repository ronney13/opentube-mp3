@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" goto Pronto
echo [1/2] Criando ambiente virtual...
where py >nul 2>&1
if not errorlevel 1 (
    py -3 -m venv .venv
) else (
    python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" goto Erro

:Pronto
".venv\Scripts\python.exe" -c "import yt_dlp" >nul 2>&1
if not errorlevel 1 goto Rodar
echo [2/2] Instalando yt-dlp (precisa de internet na primeira vez)...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto Erro

:Rodar
echo.
echo Iniciando OpenTube MP3...
".venv\Scripts\python.exe" main.py
exit /b 0

:Erro
echo.
echo Falha na inicializacao. Confira se o Python 3.11+ esta instalado.
pause
exit /b 1
