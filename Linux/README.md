# Empacotamento Linux — OpenTube MP3 1.1.0

Esta pasta gera quatro formatos. Rode os comandos **na raiz do repositório**
(onde estão `main.py`, `app.py`, `requirements.txt`, `LICENSE` etc.), em uma
máquina Linux. Os scripts Python também funcionam no Windows, mas `.rpm`,
`.AppImage` e `.flatpak` exigem Linux. Nenhum comando abaixo faz commit/push.

| Formato | Arquivo gerado | Onde |
| --- | --- | --- |
| DEB (Ubuntu/Debian) | `opentube-mp3_1.1.0_all.deb` | `Installer/output/` |
| RPM (Fedora/RHEL) | `opentube-mp3-1.1.0-1*.noarch.rpm` | `~/rpmbuild/RPMS/noarch/` |
| AppImage (x86_64) | `OpenTubeMP3-1.1.0-x86_64.AppImage` | `Installer/output/` |
| Flatpak | `com.opentubemp3.OpenTubeMP3.flatpak` | `Installer/output/` |

## Ubuntu / Debian

```sh
# 1) Pacote .deb (gerado com Python puro, sem dpkg-deb)
python3 Linux/build_deb.py
sudo apt install ./Installer/output/opentube-mp3_1.1.0_all.deb
opentube-mp3

# 2) AppImage
sudo apt update
sudo apt install python3 python3-tk python3-pip python3-venv ffmpeg \
    curl file desktop-file-utils libfuse2
sh Linux/appimage/build_appimage.sh
./Installer/output/OpenTubeMP3-1.1.0-x86_64.AppImage

# 3) Flatpak
sudo apt install flatpak flatpak-builder
sh Linux/flatpak/build_flatpak.sh
flatpak run com.opentubemp3.OpenTubeMP3
```

Dependências do `.deb`: `python3`, `python3-tk`, `ffmpeg` e `yt-dlp` (todas em
`Depends`, porque o aplicativo importa `yt-dlp` na inicialização).

Para gerar tudo de uma vez em Linux: `sh Linux/build_all.sh`.
No Windows sem Linux instalado, `Linux\instalar_wsl.bat` instala o WSL+Ubuntu
(requer administrador e reinício).

## Fedora

```sh
# 1) RPM (build_rpm.sh gera o tarball, compila e instala)
sudo dnf install rpm-build python3-tkinter ffmpeg   # ffmpeg: RPM Fusion
sh Linux/rpm/build_rpm.sh
opentube-mp3

#    Build manual do RPM sem o script (Source0 em Installer/output/):
#    python3 Linux/rpm/build_rpm_source.py
#    rpmbuild -bb --define "_sourcedir $PWD/Installer/output" \
#        Linux/rpm/opentube-mp3.spec
#    sudo dnf install ~/rpmbuild/RPMS/noarch/opentube-mp3-1.1.0-*.rpm

# 2) AppImage
sudo dnf install python3 python3-tkinter python3-pip ffmpeg curl file \
    desktop-file-utils fuse fuse-libs
sh Linux/appimage/build_appimage.sh
./Installer/output/OpenTubeMP3-1.1.0-x86_64.AppImage

# 3) Flatpak
sudo dnf install flatpak flatpak-builder
sh Linux/flatpak/build_flatpak.sh
flatpak run com.opentubemp3.OpenTubeMP3
```

## Observações

- O `.deb` é `Architecture: all` (código Python puro). O `.rpm` é `noarch`.
- O AppImage usa o Python e o FFmpeg do host; só o `yt-dlp` vai embutido.
  Se o FUSE não estiver disponível: `APPIMAGE_EXTRACT_AND_RUN=1 ./OpenTubeMP3-1.1.0-x86_64.AppImage`.
- O Flatpak usa runtime `org.freedesktop.Platform//24.08`, compila Tcl/Tk e
  Python 3.12 próprios e instala o `yt-dlp` do wheel local (hash fixo).
- `Linux/flatpak/app.py`, `downloader.py`, `main.py`, `cli.py`, `icon.ico`,
  `icon.png` e o `.png` do ID são **gerados** por `prepare_assets.py`; não edite
  essas cópias — altere os arquivos da raiz e rode o script.
- Detalhes específicos de cada formato estão em `appimage/README.md`.
