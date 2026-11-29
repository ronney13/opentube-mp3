# AppImage do OpenTube MP3 1.1.1

Este diretorio contem os arquivos necessarios para gerar
`OpenTubeMP3-1.1.1-x86_64.AppImage` em uma maquina **Linux**.

## O que o AppImage inclui

- Codigo Python do aplicativo (`main.py`, `app.py`, `downloader.py`, `cli.py`).
- `AppRun`, icone PNG 128x128 e arquivo `.desktop` com o ID
  `com.opentubemp3.OpenTubeMP3`.
- `yt-dlp` embutido em `usr/lib`: o script de build instala o pacote com `pip`
  e o `AppRun` coloca esse diretorio no `PYTHONPATH` antes de iniciar.

O binario final **nao pode ser gerado no Windows**: o `appimagetool` precisa
de um sistema Linux com **FUSE** (`libfuse2` em Ubuntu/Debian) montado e
funcionando. Se o FUSE nao estiver disponivel, o appimagetool pode ser executado
com `APPIMAGE_EXTRACT_AND_RUN=1`, mas a geracao padrao pressupoe FUSE.

## Requisitos no host

O AppImage nao carrega Python nem FFmpeg dentro dele. A maquina que executar
o arquivo precisa ter:

- `python3` (>= 3.8) no `PATH`;
- modulo `tkinter` do Python (`python3-tk` no Ubuntu/Debian,
  `python3-tkinter` no Fedora);
- `pip` no host apenas no momento da compilação (o `yt-dlp` vai embutido);
- `desktop-file-utils` e `file`: o `appimagetool` **exige** os comandos
  `desktop-file-validate` e `file` no `PATH` e aborta se faltarem;
- `python3-venv` (opcional): usado apenas se o `pip` estiver bloqueado por
  PEP 668 e nem `--break-system-packages` funcionar;
- `ffmpeg` no `PATH` (instale `ffmpeg` pelo gerenciador de pacotes).

O `AppRun` verifica `python3` e `ffmpeg` antes de iniciar e exibe uma mensagem
clara caso falte algum.

## Como gerar

Em Ubuntu/Debian:

```sh
sudo apt install python3 python3-tk python3-pip python3-venv ffmpeg \
    curl file desktop-file-utils libfuse2
sh Linux/appimage/build_appimage.sh
```

Em Fedora:

```sh
sudo dnf install python3 python3-tkinter python3-pip ffmpeg curl file \
    desktop-file-utils fuse fuse-libs
sh Linux/appimage/build_appimage.sh
```

O script baixa `appimagetool-x86_64.AppImage` do releases continuo do
AppImageKit, valida a magica `AI\02` do arquivo baixado, monta um `AppDir`
temporario em `Linux/appimage/build/` e grava o resultado em
`Installer/output/OpenTubeMP3-1.1.1-x86_64.AppImage` com permissao de execucao.
A arquitetura e passada explicitamente (`ARCH=x86_64`) porque o `appimagetool`
a infere de bibliotecas `*.so.*` e este AppDir e quase todo em Python puro.
Se o `pip` do sistema estiver protegido por PEP 668 (Ubuntu 24.04), o script
tenta `--break-system-packages` — que ainda grava somente dentro do AppDir —
e, como ultimo recurso, um venv temporario.

Para usar:

```sh
chmod +x OpenTubeMP3-1.1.1-x86_64.AppImage
./OpenTubeMP3-1.1.1-x86_64.AppImage
```
