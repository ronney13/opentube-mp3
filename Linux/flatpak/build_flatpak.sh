#!/bin/sh
# Constroi e instala o Flatpak do OpenTube MP3, depois gera um bundle .flatpak.
# Rode em um Linux com flatpak e flatpak-builder instalados:
#   sudo apt install flatpak flatpak-builder   (Ubuntu/Debian)
#   sudo dnf install flatpak flatpak-builder   (Fedora)
set -e

cd "$(dirname "$0")"
HERE=$(pwd)
ROOT=$(cd ../.. && pwd)
OUT="$ROOT/Installer/output"
APP_ID="com.opentubemp3.OpenTubeMP3"
RUNTIME_VERSION="24.08"

echo "==> 1/5 Configurando o Flathub"
flatpak remote-add --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo

echo "==> 2/5 Instalando runtime, SDK e extensao de codecs"
flatpak install -y flathub \
    "org.freedesktop.Platform//$RUNTIME_VERSION" \
    "org.freedesktop.Sdk//$RUNTIME_VERSION" \
    "org.freedesktop.Platform.ffmpeg-full//$RUNTIME_VERSION"

echo "==> 3/5 Atualizando icone e codigo-fonte"
python3 prepare_assets.py

echo "==> 4/5 Compilando e instalando"
flatpak-builder --user --install --force-clean "$HERE/build-dir" "$APP_ID.json"

echo "==> 5/5 Gerando o bundle .flatpak"
mkdir -p "$OUT"
flatpak build-bundle "$HOME/.local/share/flatpak/repo" "$OUT/$APP_ID.flatpak" "$APP_ID" stable

echo ""
echo "Concluido:"
echo "  Instalado: flatpak run $APP_ID"
echo "  Bundle:    $OUT/$APP_ID.flatpak"
