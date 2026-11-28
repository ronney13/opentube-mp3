<#
    Assina digitalmente os instaladores do OpenTube MP3 (EXE e MSI).

    Uso local com PFX:
      powershell -ExecutionPolicy Bypass -File Windows\sign.ps1 `
        -PfxPath C:\caminho\cert.pfx -Password "senha"

    Uso com certificado ja instalado na maquina (token EV, por exemplo):
      powershell -ExecutionPolicy Bypass -File Windows\sign.ps1 `
        -Thumbprint "A1B2C3..."

    Variaveis de ambiente aceitas (usadas pelo GitHub Actions):
      SIGNING_CERT_PATH, SIGNING_CERT_PASSWORD, SIGNING_CERT_SHA1

    Por padrao assina todos os .exe e .msi de Installer\output e adiciona
    um carimbo do tempo RFC 3161 (timestamp.digicert.com).
#>
[CmdletBinding()]
param(
    [string]$PfxPath = $env:SIGNING_CERT_PATH,
    [string]$Password = $env:SIGNING_CERT_PASSWORD,
    [string]$Thumbprint = $env:SIGNING_CERT_SHA1,
    [string]$TimestampUrl = 'http://timestamp.digicert.com',
    [switch]$NoTimestamp,
    [string[]]$Files
)

$ErrorActionPreference = 'Stop'

function Find-SignTool {
    $cmd = Get-Command signtool.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }

    $pf86 = [Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
    $pf = [Environment]::GetEnvironmentVariable('ProgramFiles')
    $roots = @($pf86, $pf) | Where-Object { $_ }
    foreach ($root in $roots) {
        $candidates = @(
            (Join-Path $root 'Windows Kits\10\bin\*\x64\signtool.exe'),
            (Join-Path $root 'Windows Kits\10\bin\x64\signtool.exe'),
            (Join-Path $root 'Windows Kits\11\bin\*\x64\signtool.exe')
        )
        foreach ($padrao in $candidates) {
            $achados = @(Get-Item -Path $padrao -ErrorAction SilentlyContinue)
            if ($achados.Count -gt 0) {
                return ($achados | Sort-Object { $_.FullName } -Descending | Select-Object -First 1).FullName
            }
        }
    }
    throw 'signtool.exe nao encontrado. Instale o Windows SDK (10 ou 11).'
}

$signtool = Find-SignTool
Write-Host "Usando: $signtool" -ForegroundColor Cyan

$root = Split-Path -Parent $PSScriptRoot
if (-not $Files -or $Files.Count -eq 0) {
    $Files = @(Get-ChildItem -Path (Join-Path $root 'Installer\output') -File |
               Where-Object { $_.Extension -in '.exe', '.msi' } |
               ForEach-Object { $_.FullName })
}
if (-not $Files -or $Files.Count -eq 0) {
    throw 'Nenhum .exe ou .msi encontrado em Installer\output. Gere os instaladores primeiro.'
}

$argsSign = @('sign', '/fd', 'SHA256')
if ($PfxPath) {
    if (-not (Test-Path -LiteralPath $PfxPath)) { throw "PFX nao encontrado: $PfxPath" }
    $argsSign += @('/f', $PfxPath)
    if ($Password) { $argsSign += @('/p', $Password) }
    Write-Host 'Modo: certificado em arquivo PFX.' -ForegroundColor Cyan
} elseif ($Thumbprint) {
    $argsSign += @('/sha1', ($Thumbprint -replace '\s', ''))
    Write-Host 'Modo: certificado instalado na maquina (thumbprint).' -ForegroundColor Cyan
} else {
    throw 'Informe -PfxPath, -Thumbprint ou as variaveis SIGNING_CERT_PATH / SIGNING_CERT_SHA1.'
}

if (-not $NoTimestamp) {
    $argsSign += @('/tr', $TimestampUrl, '/td', 'SHA256')
    Write-Host "Timestamp RFC 3161: $TimestampUrl" -ForegroundColor Cyan
}

foreach ($arquivo in $Files) {
    if (-not (Test-Path -LiteralPath $arquivo)) { throw "Arquivo ausente: $arquivo" }
    Write-Host "Assinando: $(Split-Path -Leaf $arquivo)" -ForegroundColor Cyan
    & $signtool @argsSign $arquivo
    if ($LASTEXITCODE -ne 0) { throw "Falha ao assinar: $arquivo (exit $LASTEXITCODE)" }

    & $signtool verify /pa $arquivo | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Assinatura invalida apos assinar: $arquivo" }
    Write-Host "  OK: $(Split-Path -Leaf $arquivo)" -ForegroundColor Green
}

Write-Host ''
Write-Host 'Todos os binarios foram assinados e verificados.' -ForegroundColor Green
