@echo off
setlocal
cd /d "%~dp0"

rem Pause somente quando executado por duplo clique (console interativo).
set "PAUSE_AT_END=1"
echo %CMDCMDLINE% | findstr /i /c:"/c" >nul && set "PAUSE_AT_END=0"
if /i "%~1"=="--no-pause" set "PAUSE_AT_END=0"

rem Localiza o ISCC no PATH ou nas instalacoes padrao (v7 e v6, 32/64 bits).
set "ISCC="
for /f "delims=" %%i in ('where ISCC 2^>nul') do if not defined ISCC set "ISCC=%%i"
for %%P in (
  "%LOCALAPPDATA%\Programs\Inno Setup 7\ISCC.exe"
  "%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe"
  "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
  "%ProgramFiles%\Inno Setup 7\ISCC.exe"
  "%ProgramFiles%\Inno Setup 6\ISCC.exe"
) do if not defined ISCC if exist "%%~P" set "ISCC=%%~P"

if not defined ISCC (
  echo Inno Setup nao encontrado.
  echo Instale com: winget install JRSoftware.InnoSetup.7
  goto :falha
)

if not exist "dist\OpenTube MP3.exe" (
  echo Execute build.bat primeiro para gerar o executavel do programa.
  goto :falha
)

echo Compilando com: %ISCC%
pushd "%~dp0Installer" || goto :falha
"%ISCC%" "setup.iss"
set "RC=%errorlevel%"
popd
if not "%RC%"=="0" goto :falha

echo.
echo Instalador gerado em: Installer\output
if "%PAUSE_AT_END%"=="1" pause
exit /b 0

:falha
echo.
echo [ERRO] Nao foi possivel gerar o instalador Inno Setup.
if "%PAUSE_AT_END%"=="1" pause
exit /b 1
