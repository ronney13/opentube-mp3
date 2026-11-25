# Cria o atalho "OpenTube MP3" na area de trabalho do usuario.
# Pode ser executado de novo a qualquer momento para recriar o atalho.
$proj = Split-Path -Parent $MyInvocation.MyCommand.Definition
$pythonw = Join-Path $proj '.venv\Scripts\pythonw.exe'
$main = Join-Path $proj 'main.py'
$icone = Join-Path $proj 'icon.ico'

# Se o ambiente virtual ainda nao existir, aponta para o run.bat.
$alvo = $pythonw
$argumentos = ''
if (-not (Test-Path $pythonw)) {
    $alvo = Join-Path $proj 'run.bat'
} elseif (Test-Path $main) {
    $argumentos = '"' + $main + '"'
}

$shell = New-Object -ComObject WScript.Shell
$areaTrabalho = [Environment]::GetFolderPath('Desktop')
$caminhoAtalho = Join-Path $areaTrabalho 'OpenTube MP3.lnk'

$atalho = $shell.CreateShortcut($caminhoAtalho)
$atalho.TargetPath = $alvo
$atalho.Arguments = $argumentos
$atalho.WorkingDirectory = $proj
if (Test-Path $icone) {
    $atalho.IconLocation = "$icone,0"
}
$atalho.Description = 'OpenTube MP3 - conversor de audio livre e open source'
$atalho.Save()

Write-Host "Atalho criado: $caminhoAtalho"
