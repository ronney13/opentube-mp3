@echo off
setlocal
echo ============================================================
echo  Instala o WSL com Ubuntu para compilar RPM, AppImage e Flatpak
echo  no Windows. REQUER ADMINISTRADOR E REINICIO DO COMPUTADOR.
echo ============================================================
echo.
echo Pressione Ctrl+C para cancelar ou qualquer tecla para continuar.
pause >nul

wsl --install -d Ubuntu
if errorlevel 1 (
    echo Falha ao instalar o WSL. Execute como Administrador.
    pause
    exit /b 1
)

echo.
echo WSL instalado. REINICIE o computador antes de continuar.
echo Depois, no Ubuntu:
echo   sudo apt update
echo   sudo apt install python3 python3-venv python3-tk python3-pip ffmpeg rpm curl file desktop-file-utils libfuse2 flatpak flatpak-builder
echo   cd /mnt/c/Users/ronne/Documents/Projeto\ Padrão/OpenTubeMP3
echo   sh Linux/build_all.sh
pause
