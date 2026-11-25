#!/bin/sh
# Constroi e instala o pacote RPM do OpenTube MP3 em Fedora/RHEL.
# Rode este script em uma maquina Linux (nao funciona no Windows):
#   sh Linux/rpm/build_rpm.sh
set -e

cd "$(dirname "$0")"
ROOT=$(cd ../.. && pwd)
OUT="$ROOT/Installer/output"
NAME="opentube-mp3"
VERSION="1.1.0"
TARBALL="$OUT/$NAME-$VERSION.tar.gz"

echo "==> 1/5 Preparando o tarball de fontes"
if [ ! -f "$TARBALL" ]; then
    python3 build_rpm_source.py
else
    echo "Tarball ja existe: $TARBALL"
fi

echo "==> 2/5 Verificando rpmbuild"
if ! command -v rpmbuild >/dev/null 2>&1; then
    if [ "$(id -u)" -eq 0 ]; then
        dnf install -y rpm-build
    else
        sudo dnf install -y rpm-build
    fi
fi

echo "==> 3/5 Copiando fontes e spec para o rpmbuild"
mkdir -p "$HOME/rpmbuild/SOURCES" "$HOME/rpmbuild/SPECS"
cp -f "$TARBALL" "$HOME/rpmbuild/SOURCES/"
cp -f "$NAME.spec" "$HOME/rpmbuild/SPECS/"

echo "==> 4/5 Compilando o RPM"
rpmbuild -ba "$HOME/rpmbuild/SPECS/$NAME.spec"

echo "==> 5/5 Instalando o RPM"
RPM=$(find "$HOME/rpmbuild/RPMS" -name "$NAME-$VERSION-*.rpm" -type f | head -n 1)
if [ -z "$RPM" ]; then
    echo "Erro: RPM nao encontrado em $HOME/rpmbuild/RPMS" >&2
    exit 1
fi
if [ "$(id -u)" -eq 0 ]; then
    dnf install -y "$RPM"
else
    sudo dnf install -y "$RPM"
fi

echo ""
echo "Concluido:"
echo "  RPM:       $RPM"
echo "  Comando:   opentube-mp3"
