@echo off
setlocal
cd /d "%~dp0"

set "ISCC=C:\Users\ronne\AppData\Local\Programs\Inno Setup 7\ISCC.exe"
if not exist "%ISCC%" (
    where ISCC >nul 2>&1
    if not errorlevel 1 (
        for /f "delims=" %%i in ('where ISCC') do set "ISCC=%%i"
    ) else (
        echo Inno Setup 7 nao encontrado.
        echo Instale com:  winget install JRSoftware.InnoSetup.7
        pause
        exit /b 1
    )
)

if not exist "..\dist\OpenTube MP3.exe" (
    echo Execute build.bat primeiro para gerar o executavel do programa.
    pause
    exit /b 1
)

pushd "%~dp0Installer"
"%ISCC%" "setup.iss"
popd

echo.
echo Instalador gerado em: Installer\output
pause
