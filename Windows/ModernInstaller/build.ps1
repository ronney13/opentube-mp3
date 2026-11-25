<#
    Gera os instaladores do OpenTube MP3:
      - MSI (WiX 5)
      - EXE moderno em WPF que incorpora o MSI
    Uso: powershell -ExecutionPolicy Bypass -File Windows\ModernInstaller\build.ps1
#>
$ErrorActionPreference = 'Stop'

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
    if (-not (Test-Path $file)) { throw "Arquivo obrigatorio ausente: $file" }
}

$wixCmd = Get-Command wix -ErrorAction SilentlyContinue
if ($wixCmd) { $wix = $wixCmd.Source } else { $wix = 'C:\Users\ronne\.dotnet\tools\wix.exe' }
if (-not (Test-Path $wix)) { throw "WiX nao encontrado: $wix" }

Write-Host '==> 1/2 Gerando o MSI (WiX 5)...' -ForegroundColor Cyan
& $wix build $wxs -ext WixToolset.UI.wixext -platform x64 -culture pt-BR `
  -d "SourceDir=$root" -d "IconPath=$icon" -d "LicenseRtf=$licenseRtf" -o $msi
if ($LASTEXITCODE -ne 0) { throw 'Falha ao gerar o MSI.' }

Write-Host '==> 2/2 Compilando o instalador moderno (WPF)...' -ForegroundColor Cyan
$netfx  = 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319'
$wpf    = Join-Path $netfx 'WPF'
$refs = @(
  "$netfx\mscorlib.dll", "$netfx\System.dll", "$netfx\System.Core.dll",
  "$netfx\System.Xml.dll", "$netfx\System.Xaml.dll",
  "$netfx\System.Windows.Forms.dll", "$netfx\System.Drawing.dll",
  "$wpf\PresentationCore.dll", "$wpf\PresentationFramework.dll", "$wpf\WindowsBase.dll"
) | ForEach-Object { "/reference:`"$_`"" }

$csc = Join-Path $netfx 'csc.exe'
& $csc /nologo /target:winexe /platform:anycpu /optimize+ `
  "/win32manifest:$manifest" `
  "/out:$exe" `
  "/resource:$msi,Payload.msi" `
  "/resource:$license,License.txt" `
  "/resource:$icon,AppIcon.ico" `
  $refs $source
if ($LASTEXITCODE -ne 0) { throw 'Falha ao compilar o instalador moderno.' }

Write-Host ''
Write-Host 'Concluido:' -ForegroundColor Green
Get-ChildItem $out | Select-Object Name, @{n='MB'; e={[math]::Round($_.Length / 1MB, 1)}} |
  Format-Table -AutoSize
