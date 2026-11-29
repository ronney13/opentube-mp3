# OpenTube MP3

Um conversor de vídeo → áudio **100% gratuito e open source**, criado como alternativa livre ao *4K YouTube to MP3*.

> **Sobre "pegar o código"**: o 4K YouTube to MP3 é um programa **proprietário** (código fechado), então não existe código-fonte público para ser copiado. Este projeto foi **escrito do zero** por mim e usa apenas bibliotecas livres. Nada foi copiado do programa original.

Histórico de mudanças: `CHANGELOG.md`.

## O que ele faz

- Cola um ou vários links (um por linha) e baixa o **áudio**.
- Converte para **MP3**, M4A, WAV ou OGG com a qualidade escolhida (VBR, 320, 256, 192 ou 128 kbps).
- Aceita **playlists** (baixa todos os itens da lista).
- Mostra fila de downloads, progresso, velocidade e tempo restante.
- Botão **Cancelar** para interromper.
- Lembrança automática das configurações (pasta, formato, qualidade e tema): `%APPDATA%\OpenTubeMP3\settings.json` no Windows e `~/.config/OpenTubeMP3/settings.json` no Linux.
- **Modo claro/escuro**: botão no canto superior direito do cabeçalho (☾ / ☀). A escolha fica salva e é aplicada ao abrir o programa de novo; no Windows a barra de título acompanha o tema.
- **Busca integrada no YouTube**: digite o termo, clique em *Buscar* e dê duplo clique no resultado para adicioná-lo aos links.
- **Tags ID3 e capa**: gravam título, artista, ano e a miniatura do vídeo dentro do MP3 (opcional, via caixa "Salvar tags ID3 e capa do vídeo").
- **Atalho na área de trabalho** com ícone próprio (`criar_atalho.bat` recria quando quiser).
- Interface em português, com temas claro e escuro e ícone próprio na janela.

## Tecnologias usadas (todas livres)

| Componente | Função | Licença |
|---|---|---|
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | localizar e baixar os streams | Unlicense (domínio público) |
| [FFmpeg](https://ffmpeg.org/) | extrair/converter o áudio | LGPL ou GPL (depende do build) |
| Tkinter | interface gráfica | incluído no Python (PSF License) |
| Código deste projeto | interface + regras | MIT (ver `LICENSE`) |

## Instalação no Windows (recomendada)

1. Execute **`Installer\output\OpenTubeMP3-Setup-v1.1.1.exe`** (≈ 81 MB).
2. O assistente moderno (português ou inglês) instala tudo em `C:\Program Files\OpenTube MP3`.
   - **Não é preciso ter Python nem FFmpeg instalados**: o Python vem dentro de `OpenTube MP3.exe` e o FFmpeg vem junto do programa.
3. Nas opções de atalhos, deixe marcado **Criar atalho na área de trabalho** (e o do menu Iniciar, se quiser).
4. Ao terminar, você tem: atalho na área de trabalho, atalho no menu Iniciar e desinstalador registrado no Windows.

Para desinstalar: *Configurações → Aplicativos → OpenTube MP3* ou execute `unins000.exe` na pasta de instalação.

Validações realizadas: assistente Inno Setup, MSI (instalação administrativa com `msiexec /a`) e EXE moderno gerados com sucesso; atalhos, FFmpeg embutido e desinstalador registrados no pacote. O download/conversão depende de rede e do site de origem.

## Instaladores disponíveis (Windows + Linux)

| Plataforma | Arquivo em `Installer/output/` | Instalação |
|---|---|---|
| Windows 10/11 — assistente moderno (WPF, tema claro/escuro) | `OpenTubeMP3-Setup-Moderno.exe` | duplo clique |
| Windows 10/11 — assistente Inno Setup | `OpenTubeMP3-Setup-v1.1.1.exe` | duplo clique |
| Windows — pacote MSI | `OpenTubeMP3-Setup.msi` | `msiexec /i OpenTubeMP3-Setup.msi` |
| Ubuntu / Debian / Mint | `opentube-mp3_1.1.1_all.deb` | `sudo apt install ./opentube-mp3_1.1.1_all.deb` |
| Fedora / RHEL / openSUSE | `opentube-mp3-1.1.1-1.noarch.rpm` | `sudo dnf install ./opentube-mp3-1.1.1-1.noarch.rpm` |
| Linux universal | `OpenTubeMP3-1.1.1-x86_64.AppImage` | `chmod +x` e execute |
| Linux com sandbox | `com.opentubemp3.OpenTubeMP3.flatpak` | `flatpak install ./com.opentubemp3.OpenTubeMP3.flatpak` |

> macOS e iOS **não** estão incluídos nesta entrega: não é possível compilar nem
> assinar aplicativos Apple a partir deste Windows. O código é Python/Tkinter;
> para iOS seria necessário reescrever a interface em SwiftUI e ter conta Apple
> Developer.

> **Assinatura digital:** os binários Windows podem ser assinados com certificado
> OV/EV. Veja `Windows/SIGNING.md`; o GitHub Actions assina automaticamente quando
> os secrets `SIGNING_CERT_PFX` e `SIGNING_CERT_PASSWORD` estão configurados.
> Para projetos open source existe também a **SignPath Foundation**, que assina
> gratuitamente — detalhes no mesmo guia.

### Como gerar cada instalador

No Windows (tudo o que é possível gerar aqui):

```bat
compilar_tudo.bat
```

Ou, separadamente:

```bat
build.bat
powershell -ExecutionPolicy Bypass -File Windows\baixar_ffmpeg.ps1
powershell -ExecutionPolicy Bypass -File Windows\ModernInstaller\build.ps1
python Linux\build_deb.py
python Linux\rpm\build_rpm_source.py
```

Em uma máquina Linux (Debian/Ubuntu/Fedora):

```bash
sudo apt install rpm python3-tk ffmpeg          # ou: sudo dnf install rpm-build python3-tkinter ffmpeg
rpmbuild --define "_topdir $PWD/rpmbuild" \
         --define "_sourcedir $PWD/Installer/output" \
         -bb Linux/rpm/opentube-mp3.spec
bash Linux/appimage/build_appimage.sh
sudo apt install flatpak flatpak-builder
flatpak remote-add --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
bash Linux/flatpak/build_flatpak.sh
```

O GitHub Actions (`.github/workflows/build.yml`) faz todo esse processo
automaticamente ao receber uma tag `v...` e publica os arquivos no Release.
Instruções para criar o repositório e dar push: `PUBLISH.md`.

## Como usar a partir do código-fonte

1. Tenha o **Python 3.11 ou mais recente** instalado:

   ```bat
   winget install Python.Python.3.12
   ```

   No Linux (Ubuntu/Debian): `sudo apt install python3 python3-venv python3-tk ffmpeg`

2. Tenha o **FFmpeg** instalado (necessário para converter para MP3):

   ```bat
   winget install Gyan.FFmpeg
   ```

   > Feche e reabra o terminal após instalar, para o PATH ser atualizado.

3. No Windows, dê **duplo clique em `run.bat`**. No Linux:

   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   .venv/bin/python main.py
   ```

   - Na primeira execução no Windows, `run.bat` cria a `.venv` e instala o `yt-dlp` automaticamente (precisa de internet).
   - Nas próximas vezes, abre direto.

4. Cole o link, escolha pasta/formato/qualidade e clique em **Baixar áudio**.

### Gerando um `.exe`

Dê duplo clique em `build.bat`. Ele usa PyInstaller e gera `dist\OpenTube MP3.exe`.
A pasta `dist/` não é versionada no Git — ela existe apenas depois da compilação
(ou na cópia local usada para gerar os instaladores).
O FFmpeg continua precisando estar instalado no computador para rodar o `.exe` solto;
os instaladores já incluem o FFmpeg.

Para gerar o **instalador completo**, dê duplo clique em `compilar_tudo.bat`
(todos os formatos) ou `compilar_instalador.bat` (apenas o EXE do Inno Setup).
O Inno Setup 7 é gratuito para uso não comercial e lê `Installer\setup.iss`.
O MSI e o EXE moderno são gerados por `Windows\ModernInstaller\build.ps1`.
O resultado fica em `Installer\output\`.

> **Nota:** um `.exe` solto na pasta do projeto pode ser bloqueado pela política de
> controle de aplicativos do Windows. O instalador resolve isso: ele coloca o programa
> em `C:\Program Files`, onde a execução é permitida. Use o instalador.

### Modo linha de comando (opcional)

```bat
.venv\Scripts\python.exe main.py "https://www.youtube.com/watch?v=..." -o "C:\Musicas" -f mp3 -q 192
```

Opções: `-o/--output`, `-f/--format` (mp3, m4a, wav, ogg), `-q/--quality` (0, 320, 256, 192, 128).

## Estrutura do projeto

```
OpenTubeMP3/
├── main.py, app.py, downloader.py, cli.py  # código do aplicativo
├── run.bat                    # inicializador para Windows
├── build.bat                  # gera o .exe com PyInstaller
├── compilar_tudo.bat          # gera todos os instaladores possíveis no Windows
├── compilar_instalador.bat    # apenas o instalador Inno Setup
├── requirements.txt           # dependências Python
├── icon.ico                   # ícone do programa e do atalho
├── Windows/
│   ├── baixar_ffmpeg.ps1      # baixa o FFmpeg incorporado
│   └── ModernInstaller/       # MSI (WiX 5) + EXE moderno (WPF)
├── Installer/
│   ├── setup.iss              # instalador Inno Setup (EXE)
│   ├── payload/ffmpeg.exe     # FFmpeg embutido (não versionado)
│   ├── THIRD-PARTY-NOTICES.txt
│   └── output/                # instaladores gerados (não versionados)
├── Linux/
│   ├── build_deb.py           # gera o .deb (funciona no Windows)
│   ├── README.md              # resumo dos formatos Linux
│   ├── rpm/
│   │   ├── build_rpm_source.py # gera o .tar.gz para o rpmbuild
│   │   └── opentube-mp3.spec
│   ├── appimage/              # AppDir + build_appimage.sh
│   └── flatpak/               # manifesto + build_flatpak.sh
├── .github/workflows/build.yml # CI + releases automáticos
├── PUBLISH.md                 # como criar o repositório no GitHub
├── LICENSE                    # MIT
└── .venv/                     # criado automaticamente pelo run.bat
```

### Atalho na área de trabalho

O instalador cria o atalho **OpenTube MP3** na área de trabalho (pública) e no menu
Iniciar, apontando para `C:\Program Files\OpenTube MP3\OpenTube MP3.exe`.

Se você usa a versão código-fonte, `criar_atalho.bat` cria um atalho alternativo que
aponta para o Python da pasta `.venv`.

## Solução de problemas

| Sintoma | Solução |
|---|---|
| "FFmpeg não encontrado" | Instale com `winget install Gyan.FFmpeg` e reinicie o programa. |
| "Sign in to confirm you're not a bot" | Atualize a engine: `.venv\Scripts\python.exe -m pip install -U yt-dlp`. Para máxima compatibilidade, instale também Node.js ou Deno. |
| "Link não suportado" | Confira se a URL está completa (começa com `https://`). |
| Download muito lento / falha | O site pode estar limitando o acesso. Aguarde e tente de novo. |
| Arquivo com nome estranho | No Windows, o yt-dlp sanitiza caracteres inválidos automaticamente; no Linux, nomes com `/` ou caracteres de controle são ajustados. |
| O Windows avisa "publicador desconhecido" / SmartScreen | Os binários não são assinados digitalmente. Verifique a procedência (este repositório) e use o instalador; com o tempo o repositório ganha reputação. |
| Quero atualizar a engine | `.venv\Scripts\python.exe -m pip install -U "yt-dlp[default]"` |
| O `.exe` diz "política de Controle de Aplicativo bloqueou este arquivo" | O Windows/antivírus da máquina está bloqueando executáveis novos. Nesse caso, use o `run.bat` (funciona normalmente) ou libere o arquivo nas políticas do sistema. |

O yt-dlp acompanha mudanças dos sites frequentemente, então mantê-lo atualizado é o melhor remédio para a maioria dos erros.

## Aviso legal e ético

Este é um programa genérico de download de mídia, com usos legítimos (arquivar seus próprios vídeos, baixar material seu ou com licença livre, podcasts, aulas que você tem direito de guardar etc.).

Use-o **apenas com conteúdo que você tem direito de baixar**. Respeite os direitos autorais e os termos de uso dos sites. O autor deste projeto não incentiva nem apoia a pirataria.

## Licença

Código deste projeto: **MIT** — veja `LICENSE`.
As dependências têm suas próprias licenças (yt-dlp: Unlicense; FFmpeg: LGPL/GPL).
