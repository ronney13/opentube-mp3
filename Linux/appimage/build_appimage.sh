#!/bin/sh
# Monta o AppDir e gera o AppImage do OpenTube MP3 1.1.0.
# Rode em uma distribuicao Linux com python3 e FUSE instalados:
#   sh Linux/appimage/build_appimage.sh
set -e

cd "$(dirname "$0")"
HERE=$(pwd)
ROOT=$(cd ../.. && pwd)
OUTPUT="$ROOT/Installer/output"
APPDIR="$HERE/build/OpenTubeMP3.AppDir"
APPNAME="OpenTubeMP3-1.1.0-x86_64.AppImage"
APP_ID="com.opentubemp3.OpenTubeMP3"
TOOL="$HERE/appimagetool-x86_64.AppImage"
TOOL_URL="https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage"

echo "==> 1/5 Preparando o AppDir"
rm -rf "$HERE/build"
mkdir -p "$APPDIR/usr/share/opentube-mp3" \
         "$APPDIR/usr/lib" \
         "$APPDIR/usr/share/applications" \
         "$APPDIR/usr/share/icons/hicolor/128x128/apps"
mkdir -p "$OUTPUT"

for arquivo in main.py app.py downloader.py cli.py icon.ico requirements.txt; do
    cp -f "$ROOT/$arquivo" "$APPDIR/usr/share/opentube-mp3/"
done

echo "==> 2/6 Incorporando o yt-dlp"
python3 -m pip install --disable-pip-version-check --target "$APPDIR/usr/lib" "yt-dlp[default]"

cp -f "$HERE/AppRun" "$APPDIR/AppRun"
chmod 755 "$APPDIR/AppRun"
ln -sf AppRun "$APPDIR/opentube-mp3"
cp -f "$HERE/$APP_ID.desktop" "$APPDIR/$APP_ID.desktop"
cp -f "$HERE/$APP_ID.desktop" "$APPDIR/usr/share/applications/$APP_ID.desktop"

echo "==> 3/6 Gerando o icone PNG 128x128"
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
    appdir / f"com.opentubemp3.OpenTubeMP3.png",
    appdir / "usr/share/icons/hicolor/128x128/apps/com.opentubemp3.OpenTubeMP3.png",
):
    destino.write_bytes(png)
    print("  icone:", destino.relative_to(appdir))
PY

echo "==> 4/6 Obtendo o appimagetool"
if [ ! -x "$TOOL" ]; then
    if command -v curl >/dev/null 2>&1; then
        curl -fL --retry 3 -o "$TOOL" "$TOOL_URL"
    elif command -v wget >/dev/null 2>&1; then
        wget -O "$TOOL" "$TOOL_URL"
    else
        echo "Erro: instale curl ou wget para baixar o appimagetool." >&2
        exit 1
    fi
    chmod +x "$TOOL"
fi

echo "==> 5/6 Gerando o AppImage"
"$TOOL" "$APPDIR" "$OUTPUT/$APPNAME"
chmod +x "$OUTPUT/$APPNAME"

echo "==> 6/6 Concluido"
echo "  AppImage: $OUTPUT/$APPNAME"
echo "  Tamanho: $(du -h "$OUTPUT/$APPNAME" | cut -f1)"
echo "  Uso: ./$APPNAME"
