<#
    Gera os instaladores do OpenTube MP3:
      - MSI (WiX 5)
      - EXE moderno em WPF que incorpora o MSI
    Uso: powershell -ExecutionPolicy Bypass -File Windows\ModernInstaller\build.ps1
#>
$ErrorActionPreference = 'Stop'

# Este script fica em OpenTubeMP3\Windows\ModernInstaller: a raiz esta dois niveis acima.
$root    = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$out     = Join-Path $root 'Installer\output'
$msi     = Join-Path $out 'OpenTubeMP3-Setup.msi'
$exe     = Join-Path $out 'OpenTubeMP3-Setup-Moderno.exe'
$wxs     = Join-Path $PSScriptRoot 'Product.wxs'
$source  = Join-Path $PSScriptRoot 'Program.cs'
$manifest= Join-Path $PSScriptRoot 'app.manifest'
$icon    = Join-Path $root 'icon.ico'
$license = Join-Path $root 'LICENSE'
$licenseRtf = Join-Path $PSScriptRoot 'license.rtf'
$appExe  = Join-Path $root 'dist\OpenTube MP3.exe'

New-Item -ItemType Directory -Force $out | Out-Null
foreach ($file in @($wxs, $source, $manifest, $icon, $license, $licenseRtf, $appExe)) {
    if (-not (Test-Path -LiteralPath $file)) { throw "Arquivo obrigatorio ausente: $file" }
}

# 1) WiX no PATH (CI) ou na pasta de ferramentas globais do usuario (dotnet tool install).
$wixCmd = Get-Command wix -ErrorAction SilentlyContinue
if ($wixCmd) {
    $wix = $wixCmd.Source
} else {
    $wix = Join-Path $env:USERPROFILE '.dotnet\tools\wix.exe'
}
if (-not (Test-Path -LiteralPath $wix)) {
    throw "WiX nao encontrado ($wix). Instale com: dotnet tool install --global wix --version 5.*"
}

# 2) Compilador C# do .NET Framework 4.x. Usa WINDIR em vez de C:\ fixo.
$netfx = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
if (-not (Test-Path -LiteralPath (Join-Path $netfx 'csc.exe'))) {
    $netfx = Join-Path $env:WINDIR 'Microsoft.NET\Framework\v4.0.30319'
}
if (-not (Test-Path -LiteralPath (Join-Path $netfx 'csc.exe'))) {
    throw 'Compilador C# do .NET Framework 4.x nao encontrado.'
}

function Assert-Magic {
    param([string]$Path, [byte[]]$Magic, [string]$Label)
    $stream = [System.IO.File]::OpenRead($Path)
    try {
        $buffer = [byte[]]::new($Magic.Length)
        $read = $stream.Read($buffer, 0, $buffer.Length)
        if ($read -ne $Magic.Length) { throw "$Label invalido (arquivo muito pequeno): $Path" }
        for ($i = 0; $i -lt $Magic.Length; $i++) {
            if ($buffer[$i] -ne $Magic[$i]) { throw "$Label com assinatura invalida: $Path" }
        }
    } finally {
        $stream.Dispose()
    }
}

Write-Host '==> 1/2 Gerando o MSI (WiX 5)...' -ForegroundColor Cyan
& $wix build $wxs -ext WixToolset.UI.wixext -platform x64 -culture pt-BR `
  -d "SourceDir=$root" -d "IconPath=$icon" -d "LicenseRtf=$licenseRtf" -o $msi
if ($LASTEXITCODE -ne 0) { throw 'Falha ao gerar o MSI.' }
Assert-Magic -Path $msi -Magic ([byte[]](0xD0, 0xCF)) -Label 'MSI'

Write-Host '==> 2/2 Compilando o instalador moderno (WPF)...' -ForegroundColor Cyan
$wpf    = Join-Path $netfx 'WPF'
$refs = @(
  "$netfx\mscorlib.dll", "$netfx\System.dll", "$netfx\System.Core.dll",
  "$netfx\System.Xml.dll", "$netfx\System.Xaml.dll",
  "$netfx\System.Windows.Forms.dll", "$netfx\System.Drawing.dll",
  "$wpf\PresentationCore.dll", "$wpf\PresentationFramework.dll", "$wpf\WindowsBase.dll"
) | ForEach-Object { "/reference:$_" }

# No PowerShell 7 nao coloque aspas literais dentro dos argumentos nativos:
# elas chegam ao csc como parte do caminho (erro CS0006). O PowerShell ja
# escapa corretamente os argumentos que contem espacos.
$csc = Join-Path $netfx 'csc.exe'
& $csc /nologo /target:winexe /platform:anycpu /optimize+ /codepage:65001 `
  "/win32manifest:$manifest" `
  "/out:$exe" `
  "/resource:$msi,Payload.msi" `
  "/resource:$license,License.txt" `
  "/resource:$icon,AppIcon.ico" `
  $refs $source
if ($LASTEXITCODE -ne 0) { throw 'Falha ao compilar o instalador moderno.' }
Assert-Magic -Path $exe -Magic ([byte[]](0x4D, 0x5A)) -Label 'EXE'

Write-Host ''
Write-Host 'Concluido:' -ForegroundColor Green
Get-ChildItem $out | Select-Object Name, @{n='MB'; e={[math]::Round($_.Length / 1MB, 1)}} |
  Format-Table -AutoSize
