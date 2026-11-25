<#
    Baixa o FFmpeg para Windows e coloca o ffmpeg.exe em Installer\payload.
    O binario nao fica versionado no GitHub por causa do tamanho (~230 MB).
    Uso: powershell -ExecutionPolicy Bypass -File Windows\baixar_ffmpeg.ps1
#>
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$payload = Join-Path $root 'Installer\payload'
$destino = Join-Path $payload 'ffmpeg.exe'
New-Item -ItemType Directory -Force $payload | Out-Null

if (Test-Path $destino) {
    Write-Host 'ffmpeg.exe ja existe em Installer\payload.' -ForegroundColor Green
    exit 0
}

$url = 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip'
$zip = Join-Path ([System.IO.Path]::GetTempPath()) 'opentube-ffmpeg.zip'
$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ('opentube-ffmpeg-' + [guid]::NewGuid().ToString('N'))

Write-Host 'Baixando FFmpeg (essentials)...' -ForegroundColor Cyan
Invoke-WebRequest -Uri $url -OutFile $zip
New-Item -ItemType Directory -Force $tmp | Out-Null
try {
    Expand-Archive -Path $zip -DestinationPath $tmp -Force
    $exe = Get-ChildItem -Path $tmp -Filter 'ffmpeg.exe' -Recurse | Select-Object -First 1
    if (-not $exe) { throw 'ffmpeg.exe nao encontrado dentro do ZIP.' }
    Copy-Item $exe.FullName $destino -Force
} finally {
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
    Remove-Item -Force $zip -ErrorAction SilentlyContinue
}

Write-Host "Pronto: $destino" -ForegroundColor Green
