#!/bin/sh
# Compila todos os formatos Linux de uma vez (rode na raiz do repositorio).
# Requisitos: python3, rpm-build, python3-tk, ffmpeg, curl, file,
# desktop-file-utils, FUSE e flatpak-builder (veja Linux/README.md).
set -eu

cd "$(dirname "$0")/.."
echo "==> .deb"
python3 Linux/build_deb.py

echo "==> fonte .rpm"
python3 Linux/rpm/build_rpm_source.py
if command -v rpmbuild >/dev/null 2>&1; then
    mkdir -p rpmbuild
    rpmbuild --define "_topdir $PWD/rpmbuild" \
             --define "_sourcedir $PWD/Installer/output" \
             -bb Linux/rpm/opentube-mp3.spec
else
    echo "rpmbuild ausente; use: sh Linux/rpm/build_rpm.sh (Fedora)"
fi

echo "==> AppImage"
sh Linux/appimage/build_appimage.sh

echo "==> Flatpak"
sh Linux/flatpak/build_flatpak.sh

echo ""
echo "Concluido. Artefatos em Installer/output (RPM em rpmbuild/RPMS)."
