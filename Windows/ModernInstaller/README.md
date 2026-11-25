# Instaladores Windows do OpenTube MP3 (v1.1.0)

Esta pasta contém as fontes dos instaladores modernos, criados com modelos baseados no projeto irmão OpenTubeVideo:

- `Installer\output\OpenTubeMP3-Setup.msi` — MSI WiX 5 (instalável diretamente, interface padrão do Windows Installer).
- `Installer\output\OpenTubeMP3-Setup-Moderno.exe` — bootstrapper WPF que incorpora o MSI, com licensedisplay, opções de atalhos, pasta de instalação, temas claro/escuro e progresso. Não substitui o instalador Inno Setup `OpenTubeMP3-Setup-v1.1.0.exe`, que continua disponível.

## Como recompilar

Requisitos: WiX 5 no PATH (ou em `C:\Users\ronne\.dotnet\tools\wix.exe`), .NET Framework 4.x (`csc.exe`), `dist\OpenTube MP3.exe`, `Installer\payload\ffmpeg.exe`, `icon.ico`, `LICENSE`, `README.md`, `Installer\THIRD-PARTY-NOTICES.txt`.

```powershell
powershell -ExecutionPolicy Bypass -File Windows\ModernInstaller\build.ps1
```

O script gera o MSI com `wix build` e depois embute MSI, licença e ícone no EXE com `csc`. O EXE solicita privilégios de administrador via `app.manifest` e usa o mesmo `ProductCode` do MSI para detectar/desinstalar o produto.

## Arquivos de origem

- `Product.wxs` — pacote MSI, componentes, atalhos e interface `WixUI_InstallDir`.
- `Program.cs` — interface do bootstrapper WPF.
- `app.manifest` — manifesto de elevação e compatibilidade.
- `license.rtf` — texto da licença MIT exibido pelo MSI.
- `build.ps1` — script de compilação dos dois formatos.
