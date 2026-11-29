#!/bin/sh
# Constroi e instala o pacote RPM do OpenTube MP3 em Fedora/RHEL.
# Rode este script em uma maquina Linux (nao funciona no Windows):
#   sh Linux/rpm/build_rpm.sh
set -eu

cd "$(dirname "$0")"
HERE=$(pwd)
ROOT=$(cd ../.. && pwd)
OUT="$ROOT/Installer/output"
NAME="opentube-mp3"
VERSION="1.1.2"
TARBALL="$OUT/$NAME-$VERSION.tar.gz"
SOURCES="$HOME/rpmbuild/SOURCES"
SPECS="$HOME/rpmbuild/SPECS"

# dnf nas versoes recentes, yum nas antigas.
if command -v dnf >/dev/null 2>&1; then
    PM=dnf
elif command -v yum >/dev/null 2>&1; then
    PM=yum
else
    PM=""
fi

root_or_sudo() {
    if [ "$(id -u)" -eq 0 ]; then
        "$@"
    elif command -v sudo >/dev/null 2>&1; then
        sudo "$@"
    else
        echo "Erro: execute como root ou instale o sudo." >&2
        exit 1
    fi
}

echo "==> 1/5 Preparando o tarball de fontes (sempre regera para nao usar fonte obsoleto)"
python3 build_rpm_source.py
[ -f "$TARBALL" ] || { echo "Erro: tarball nao gerado: $TARBALL" >&2; exit 1; }

echo "==> 2/5 Verificando rpmbuild"
if ! command -v rpmbuild >/dev/null 2>&1; then
    [ -n "$PM" ] || { echo "Erro: instale rpm-build (dnf/yum nao encontrado)." >&2; exit 1; }
    root_or_sudo "$PM" install -y rpm-build
fi
command -v rpmbuild >/dev/null 2>&1 || { echo "Erro: rpmbuild nao encontrado no PATH." >&2; exit 1; }

echo "==> 3/5 Copiando fontes e spec para o rpmbuild"
mkdir -p "$SOURCES" "$SPECS"
cp -f "$TARBALL" "$SOURCES/"
cp -f "$NAME.spec" "$SPECS/"

echo "==> 4/5 Compilando o RPM"
# _sourcedir explicito: o Source0 e encontrado mesmo sem ~/.rpmmacros.
rpmbuild -bb --define "_sourcedir $SOURCES" "$SPECS/$NAME.spec"

echo "==> 5/5 Instalando o RPM"
RPM=""
for candidato in "$HOME"/rpmbuild/RPMS/*/"$NAME-$VERSION-"*.rpm; do
    if [ -f "$candidato" ]; then
        RPM=$candidato
        break
    fi
done
if [ -z "$RPM" ]; then
    echo "Erro: RPM nao encontrado em $HOME/rpmbuild/RPMS" >&2
    exit 1
fi
[ -n "$PM" ] || { echo "Erro: instale dnf ou yum para instalar o RPM." >&2; exit 1; }
root_or_sudo "$PM" install -y "$RPM"

echo ""
echo "Concluido:"
echo "  RPM:       $RPM"
echo "  Comando:   opentube-mp3"
