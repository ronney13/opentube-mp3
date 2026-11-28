#!/bin/sh
# Constroi e instala o Flatpak do OpenTube MP3, depois gera um bundle .flatpak.
# Rode em um Linux com flatpak e flatpak-builder instalados:
#   sudo apt install flatpak flatpak-builder   (Ubuntu/Debian)
#   sudo dnf install flatpak flatpak-builder   (Fedora)
set -eu

cd "$(dirname "$0")"
HERE=$(pwd)
ROOT=$(cd ../.. && pwd)
OUT="$ROOT/Installer/output"
APP_ID="com.opentubemp3.OpenTubeMP3"
RUNTIME_VERSION="24.08"

for comando in flatpak flatpak-builder python3; do
    if ! command -v "$comando" >/dev/null 2>&1; then
        echo "Erro: '$comando' nao encontrado no PATH." >&2
        exit 1
    fi
done

echo "==> 1/5 Configurando o Flathub (usuario, sem sudo)"
# Tudo e --user: o build, as dependencias e o repo usado no build-bundle.
flatpak remote-add --user --if-not-exists flathub \
    https://flathub.org/repo/flathub.flatpakrepo

echo "==> 2/5 Instalando runtime, SDK e extensao de codecs"
flatpak install --user -y flathub \
    "org.freedesktop.Platform//$RUNTIME_VERSION" \
    "org.freedesktop.Sdk//$RUNTIME_VERSION" \
    "org.freedesktop.Platform.ffmpeg-full//$RUNTIME_VERSION"

echo "==> 3/5 Atualizando icone, licenca e codigo-fonte"
python3 prepare_assets.py

echo "==> 4/6 Compilando (repo local, branch stable)"
REPO="$HERE/repo"
rm -rf "$REPO"
flatpak-builder --user --force-clean --repo="$REPO" \
    --default-branch=stable "$HERE/build-dir" "$APP_ID.json"

echo "==> 5/6 Instalando no usuario (opcional)"
flatpak install --user -y "$REPO" "$APP_ID"

echo "==> 6/6 Gerando o bundle .flatpak"
mkdir -p "$OUT"
flatpak build-bundle "$REPO" "$OUT/$APP_ID.flatpak" "$APP_ID" stable

echo ""
echo "Concluido:"
echo "  Instalado: flatpak run $APP_ID"
echo "  Bundle:    $OUT/$APP_ID.flatpak"
