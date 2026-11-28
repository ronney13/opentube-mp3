# Instaladores Windows do OpenTube MP3 (v1.1.0)

Esta pasta contém as fontes dos instaladores modernos do OpenTube MP3. Os arquivos
gerados ficam em `Installer\output\` **na raiz do repositório**:

- `Installer\output\OpenTubeMP3-Setup.msi` — MSI WiX 5 (instalável diretamente, interface padrão do Windows Installer).
- `Installer\output\OpenTubeMP3-Setup-Moderno.exe` — bootstrapper WPF que incorpora o MSI, com licença, opções de atalhos, pasta de instalação, temas claro/escuro e progresso. Não substitui o instalador Inno Setup `OpenTubeMP3-Setup-v1.1.0.exe`, que continua disponível.

## Como recompilar

Requisitos: WiX 5 no PATH ou em `%USERPROFILE%\.dotnet\tools\wix.exe`
(`dotnet tool install --global wix --version 5.*`), .NET Framework 4.x (`csc.exe`),
`dist\OpenTube MP3.exe`, `Installer\payload\ffmpeg.exe`, `icon.ico`, `LICENSE`,
`README.md` e `Installer\THIRD-PARTY-NOTICES.txt`. Execute a partir da raiz:

```powershell
powershell -ExecutionPolicy Bypass -File Windows\ModernInstaller\build.ps1
```

O script gera o MSI com `wix build` e depois embute MSI, licença e ícone no EXE com
`csc`. O EXE solicita privilégios de administrador via `app.manifest` e detecta o
produto instalado pelo `UpgradeCode` (com fallback para o `ProductCode` atual) para
instalar/desinstalar via `msiexec`.

## Versionamento

`Product.wxs` e `Program.cs` compartilham o mesmo `ProductCode`. Ao publicar uma
versão nova, altere o `ProductCode` no MSI (o `MajorUpgrade` exige ProductCodes
diferentes) e o texto da versão no bootstrapper. Mantenha o `UpgradeCode` e os GUIDs
dos componentes para não quebrar atualizações.

## Arquivos de origem

- `Product.wxs` — pacote MSI, componentes, atalhos e interface `WixUI_InstallDir`.
- `Program.cs` — interface do bootstrapper WPF.
- `app.manifest` — manifesto de elevação e compatibilidade.
- `license.rtf` — texto da licença MIT exibido pelo MSI.
- `build.ps1` — script de compilação dos dois formatos (valida as assinaturas D0CF/MZ).
