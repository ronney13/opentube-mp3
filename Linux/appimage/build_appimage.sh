#!/bin/sh
# Monta o AppDir e gera o AppImage do OpenTube MP3 1.1.1.
# Rode em uma distribuicao Linux com python3, FUSE e desktop-file-utils:
#   sh Linux/appimage/build_appimage.sh
set -eu

cd "$(dirname "$0")"
HERE=$(pwd)
ROOT=$(cd ../.. && pwd)
OUTPUT="$ROOT/Installer/output"
APPDIR="$HERE/build/OpenTubeMP3.AppDir"
APPNAME="OpenTubeMP3-1.1.1-x86_64.AppImage"
APP_ID="com.opentubemp3.OpenTubeMP3"
TOOL="$HERE/appimagetool-x86_64.AppImage"
TOOL_URL="https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage"

# Verifica que um arquivo e realmente um AppImage tipo 2 (ELF + magica "AI\02" em 8).
is_appimage() {
    [ -f "$1" ] || return 1
    magic=$(dd if="$1" bs=1 count=11 2>/dev/null | od -An -tx1 | tr -d ' \n')
    printf '%s' "$magic" | grep -Eq '^7f454c46........414902$'
}

echo "==> 1/7 Verificando ferramentas do host"
for comando in python3 file desktop-file-validate; do
    if ! command -v "$comando" >/dev/null 2>&1; then
        echo "Erro: '$comando' nao encontrado no PATH." >&2
        case "$comando" in
            desktop-file-validate) echo "  Ubuntu: sudo apt install desktop-file-utils" >&2 ;;
            file)                  echo "  Ubuntu: sudo apt install file" >&2 ;;
        esac
        exit 1
    fi
done

echo "==> 2/7 Preparando o AppDir"
rm -rf "$HERE/build"
mkdir -p "$APPDIR/usr/share/opentube-mp3" \
         "$APPDIR/usr/lib" \
         "$APPDIR/usr/share/applications" \
         "$APPDIR/usr/share/icons/hicolor/128x128/apps"
mkdir -p "$OUTPUT"

for arquivo in main.py app.py downloader.py cli.py icon.ico requirements.txt; do
    cp -f "$ROOT/$arquivo" "$APPDIR/usr/share/opentube-mp3/"
done
cp -f "$ROOT/LICENSE" "$APPDIR/usr/share/opentube-mp3/LICENSE" 2>/dev/null || true

echo "==> 3/7 Incorporando o yt-dlp (com fallback para PEP 668)"
PIP_TARGET="$APPDIR/usr/lib"
if ! python3 -m pip install --disable-pip-version-check --target "$PIP_TARGET" "yt-dlp[default]"; then
    # Ubuntu 24.04 marca o Python do sistema como externamente gerenciado.
    # --target grava somente dentro do AppDir, entao nao altera o sistema.
    echo "==> pip bloqueado (PEP 668); tentando --break-system-packages no AppDir"
    if ! python3 -m pip install --disable-pip-version-check --break-system-packages \
            --target "$PIP_TARGET" "yt-dlp[default]"; then
        echo "==> Ultimo recurso: venv temporario"
        VENV=$(mktemp -d)
        trap 'rm -rf "$VENV"' 0 HUP INT TERM
        python3 -m venv "$VENV"
        "$VENV/bin/python" -m pip install --disable-pip-version-check \
            --target "$PIP_TARGET" "yt-dlp[default]"
        rm -rf "$VENV"
        trap - 0 HUP INT TERM
    fi
fi
if [ ! -d "$PIP_TARGET/yt_dlp" ]; then
    echo "Erro: yt_dlp nao foi instalado em $PIP_TARGET" >&2
    exit 1
fi

cp -f "$HERE/AppRun" "$APPDIR/AppRun"
chmod 755 "$APPDIR/AppRun"
ln -sf AppRun "$APPDIR/opentube-mp3"
cp -f "$HERE/$APP_ID.desktop" "$APPDIR/$APP_ID.desktop"
cp -f "$HERE/$APP_ID.desktop" "$APPDIR/usr/share/applications/$APP_ID.desktop"

echo "==> 4/7 Gerando o icone PNG 128x128"
python3 - "$ROOT" "$APPDIR" <<'PY'
import sys
from pathlib import Path

root = Path(sys.argv[1])
appdir = Path(sys.argv[2])
sys.path.insert(0, str(root / "Linux"))
from build_deb import make_icon  # noqa: E402

png = make_icon(128)
for destino in (
    appdir / "usr/share/opentube-mp3/icon.png",
    appdir / "com.opentubemp3.OpenTubeMP3.png",
    appdir / "usr/share/icons/hicolor/128x128/apps/com.opentubemp3.OpenTubeMP3.png",
):
    destino.write_bytes(png)
    print("  icone:", destino.relative_to(appdir))
PY

echo "==> 5/7 Obtendo o appimagetool"
if ! is_appimage "$TOOL"; then
    rm -f "$TOOL"
    TEMP_TOOL="$TOOL.download"
    rm -f "$TEMP_TOOL"
    if command -v curl >/dev/null 2>&1; then
        curl -fL --retry 3 -o "$TEMP_TOOL" "$TOOL_URL"
    elif command -v wget >/dev/null 2>&1; then
        wget -O "$TEMP_TOOL" "$TOOL_URL"
    else
        echo "Erro: instale curl ou wget para baixar o appimagetool." >&2
        exit 1
    fi
    # Nao confiar apenas no HTTP 200: conferir a magica do AppImage.
    if ! is_appimage "$TEMP_TOOL"; then
        rm -f "$TEMP_TOOL"
        echo "Erro: o arquivo baixado nao e um AppImage valido." >&2
        exit 1
    fi
    chmod 755 "$TEMP_TOOL"
    mv -f "$TEMP_TOOL" "$TOOL"
fi
echo "  appimagetool valido: $TOOL"

echo "==> 6/7 Gerando o AppImage"
# ARCH explicito: sem bibliotecas *.so.* no AppDir o appimagetool nao consegue
# adivinhar a arquitetura e aborta o build.
ARCH=x86_64 "$TOOL" "$APPDIR" "$OUTPUT/$APPNAME"
chmod 755 "$OUTPUT/$APPNAME"
if ! is_appimage "$OUTPUT/$APPNAME"; then
    echo "Erro: o AppImage gerado falhou na validacao da magica." >&2
    exit 1
fi

echo "==> 7/7 Concluido"
echo "  AppImage: $OUTPUT/$APPNAME"
echo "  Tamanho: $(du -h "$OUTPUT/$APPNAME" | cut -f1)"
echo "  Uso: ./$APPNAME"
