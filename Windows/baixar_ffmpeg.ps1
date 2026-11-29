<#
    Baixa o FFmpeg para Windows e coloca o ffmpeg.exe em Installer\payload.
    O binario nao fica versionado no GitHub por causa do tamanho (~230 MB).
    Uso: powershell -ExecutionPolicy Bypass -File Windows\baixar_ffmpeg.ps1
    URL e SHA256 fixados na versao 9.0.2. Defina FFMPEG_URL / FFMPEG_SHA256
    para usar outra versao (o download so prossegue se o hash conferir).
#>
$ErrorActionPreference = 'Stop'

# Windows PowerShell 5.1 pode usar TLS 1.0 por padrao, recusado por alguns CDNs.
try {
    [Net.ServicePointManager]::SecurityProtocol =
        [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
} catch { }

$root = Split-Path -Parent $PSScriptRoot
$payload = Join-Path $root 'Installer\payload'
$destino = Join-Path $payload 'ffmpeg.exe'
New-Item -ItemType Directory -Force $payload | Out-Null

$minZipBytes = 20MB
$minExeBytes = 50MB

if (Test-Path -LiteralPath $destino) {
    $existing = (Get-Item -LiteralPath $destino).Length
    if ($existing -ge $minExeBytes) {
        Write-Host "ffmpeg.exe ja existe em Installer\payload ($existing bytes)." -ForegroundColor Green
        exit 0
    }
    Write-Host "ffmpeg.exe existente e suspeito ($existing bytes); baixando novamente." -ForegroundColor Yellow
}

# Versao fixa (evita que um build "latest" mude no meio do CI).
$url = $env:FFMPEG_URL
if (-not $url) {
    $url = 'https://www.gyan.dev/ffmpeg/builds/packages/ffmpeg-9.0.2-essentials_build.zip'
}
$hashFixo = '60f467265b1e312373dbcd92200c2618a74850f98d3d078e94296bb3fa2047ba'
# Pasta unica por execucao: evita reaproveitar um ZIP parcial de uma tentativa anterior.
$tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ('opentube-ffmpeg-' + [guid]::NewGuid().ToString('N'))
$zip = Join-Path $tempRoot 'ffmpeg.zip'
$tmp = Join-Path $tempRoot 'expanded'
New-Item -ItemType Directory -Force $tmp | Out-Null

function Test-ZipMagic {
    param([string]$Path)
    $stream = [System.IO.File]::OpenRead($Path)
    try {
        $buffer = [byte[]]::new(4)
        $read = $stream.Read($buffer, 0, 4)
        return ($read -eq 4 -and $buffer[0] -eq 0x50 -and $buffer[1] -eq 0x4B -and
                ($buffer[2] -eq 0x03 -or $buffer[2] -eq 0x05 -or $buffer[2] -eq 0x07))
    } finally {
        $stream.Dispose()
    }
}

try {
    $downloaded = $false
    for ($attempt = 1; $attempt -le 3 -and -not $downloaded; $attempt++) {
        try {
            Write-Host "Baixando FFmpeg (essentials) - tentativa $attempt/3..." -ForegroundColor Cyan
            Invoke-WebRequest -Uri $url -OutFile $zip -TimeoutSec 600 -UseBasicParsing

            $length = (Get-Item -LiteralPath $zip).Length
            if ($length -lt $minZipBytes) { throw "ZIP muito pequeno: $length bytes." }
            if (-not (Test-ZipMagic $zip)) { throw 'O arquivo baixado nao e um ZIP valido (assinatura PK).' }

            $expectedHash = $env:FFMPEG_SHA256
            if (-not $expectedHash) { $expectedHash = $hashFixo }
            $actualHash = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash
            if ($actualHash.ToUpperInvariant() -ne $expectedHash.Trim().ToUpperInvariant()) {
                throw ("SHA256 nao confere: esperado {0}, obtido {1}." -f $expectedHash, $actualHash)
            }
            Write-Host "SHA256 conferido: $actualHash" -ForegroundColor Green
            $downloaded = $true
        } catch {
            Write-Warning ("Falha no download: " + $_.Exception.Message)
            Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue
            if ($attempt -lt 3) { Start-Sleep -Seconds 5 }
        }
    }
    if (-not $downloaded) { throw 'Nao foi possivel baixar o FFmpeg apos 3 tentativas.' }

    Write-Host 'Extraindo ffmpeg.exe...' -ForegroundColor Cyan
    Expand-Archive -LiteralPath $zip -DestinationPath $tmp -Force
    $exe = Get-ChildItem -LiteralPath $tmp -Filter 'ffmpeg.exe' -Recurse | Select-Object -First 1
    if (-not $exe) { throw 'ffmpeg.exe nao encontrado dentro do ZIP.' }
    if ($exe.Length -lt $minExeBytes) { throw "ffmpeg.exe incompleto: $($exe.Length) bytes." }

    Copy-Item -LiteralPath $exe.FullName -Destination $destino -Force
} finally {
    Remove-Item -LiteralPath $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
}

Write-Host "Pronto: $destino ($((Get-Item -LiteralPath $destino).Length) bytes)" -ForegroundColor Green
