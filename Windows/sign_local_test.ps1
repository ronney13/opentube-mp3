<#
    ASSINATURA APENAS PARA TESTE LOCAL.

    Cria um certificado autoassinado de Code Signing, confia nele somente no
    usuario atual e assina os instaladores. Isso NÃO elimina o aviso do
    SmartScreen para outras pessoas: para isso e necessario certificado OV/EV.
    Veja Windows\SIGNING.md.

    Uso:
      powershell -ExecutionPolicy Bypass -File Windows\sign_local_test.ps1
      powershell -ExecutionPolicy Bypass -File Windows\sign_local_test.ps1 -Remover
#>
[CmdletBinding()]
param([switch]$Remover)

$ErrorActionPreference = 'Stop'
$subject = 'CN=OpenTube MP3 - Certificado de teste local'
$root = Split-Path -Parent $PSScriptRoot
$cer = Join-Path ([IO.Path]::GetTempPath()) 'opentube-mp3-teste-local.cer'

function Get-Cert {
    Get-ChildItem Cert:\CurrentUser\My |
        Where-Object { $_.Subject -eq $subject -and $_.HasPrivateKey } |
        Select-Object -First 1
}

if ($Remover) {
    Get-ChildItem Cert:\CurrentUser\My, Cert:\CurrentUser\Root,
                Cert:\CurrentUser\TrustedPublisher -ErrorAction SilentlyContinue |
        Where-Object { $_.Subject -eq $subject } |
        ForEach-Object { Remove-Item -LiteralPath $_.PSPath -Force }
    Remove-Item -Force $cer -ErrorAction SilentlyContinue
    Write-Host 'Certificado de teste removido dos repositorios do usuario atual.' -ForegroundColor Green
    exit 0
}

$cert = Get-Cert
if (-not $cert) {
    Write-Host 'Criando certificado autoassinado de teste...' -ForegroundColor Cyan
    $cert = New-SelfSignedCertificate `
        -Type CodeSigningCert `
        -Subject $subject `
        -FriendlyName 'OpenTube MP3 (teste local)' `
        -KeyUsage DigitalSignature `
        -CertStoreLocation 'Cert:\CurrentUser\My' `
        -NotAfter (Get-Date).AddYears(2)
}

Export-Certificate -Cert $cert -FilePath $cer -Type CERT -Force | Out-Null
foreach ($store in @('Cert:\CurrentUser\Root', 'Cert:\CurrentUser\TrustedPublisher')) {
    $ja = Get-ChildItem $store -ErrorAction SilentlyContinue |
          Where-Object { $_.Thumbprint -eq $cert.Thumbprint }
    if (-not $ja) { Import-Certificate -FilePath $cer -CertStoreLocation $store | Out-Null }
}
Remove-Item -Force $cer -ErrorAction SilentlyContinue

$arquivos = @(Get-ChildItem (Join-Path $root 'Installer\output') -File |
              Where-Object { $_.Extension -in '.exe', '.msi' })
if ($arquivos.Count -eq 0) { throw 'Nenhum instalador encontrado em Installer\output.' }

foreach ($arquivo in $arquivos) {
    $resultado = Set-AuthenticodeSignature -FilePath $arquivo.FullName `
        -Certificate $cert -HashAlgorithm SHA256 `
        -TimestampServer 'http://timestamp.digicert.com' -ErrorAction SilentlyContinue
    if ($resultado.Status -ne 'Valid') {
        # Timestamp pode falhar sem rede; assina sem carimbo para o teste local.
        $resultado = Set-AuthenticodeSignature -FilePath $arquivo.FullName `
            -Certificate $cert -HashAlgorithm SHA256
    }
    if ($resultado.Status -ne 'Valid') {
        throw "Falha ao assinar $($arquivo.Name): $($resultado.Status)"
    }
    Write-Host "Assinado (teste local): $($arquivo.Name)" -ForegroundColor Green
}

Write-Host ''
Write-Host "Thumbprint: $($cert.Thumbprint)" -ForegroundColor Cyan
Write-Host 'Validacao:' -ForegroundColor Cyan
Get-ChildItem (Join-Path $root 'Installer\output') -File |
    Where-Object { $_.Extension -in '.exe', '.msi' } |
    ForEach-Object {
        $s = Get-AuthenticodeSignature $_.FullName
        '{0,-42} {1} - {2}' -f $_.Name, $s.Status, $s.SignerCertificate.Subject
    }
Write-Host ''
Write-Host 'LEMBRETE: certificado autoassinado so e confiavel neste PC.' -ForegroundColor Yellow
Write-Host 'Para remover: powershell -ExecutionPolicy Bypass -File Windows\sign_local_test.ps1 -Remover' -ForegroundColor Yellow
