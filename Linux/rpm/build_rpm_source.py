#!/usr/bin/env python3
"""Gera o tarball de fontes usado pelo spec RPM (sem rpmbuild, no Windows).

Saida: Installer/output/opentube-mp3-1.1.1.tar.gz
"""

import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))

from build_deb import make_icon  # noqa: E402

OUTPUT = ROOT / "Installer" / "output"
NAME = "opentube-mp3"
VERSION = "1.1.1"
ROOTDIR = "%s-%s" % (NAME, VERSION)
DESTINO = OUTPUT / (ROOTDIR + ".tar.gz")

APLICATIVO = ("main.py", "app.py", "downloader.py", "cli.py",
              "requirements.txt", "README.md", "LICENSE", "icon.ico")
AUXILIARES = ("opentube-mp3", "opentube-mp3.desktop")


def add_file(tar, path, arcname, mode=0o644):
    info = tarfile.TarInfo(arcname)
    info.size = path.stat().st_size
    info.mode = mode
    info.mtime = 0
    info.uid = info.gid = 0
    info.uname = info.gname = "root"
    info.type = tarfile.REGTYPE
    with open(path, "rb") as handle:
        tar.addfile(info, handle)


def build():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="opentube-mp3-rpm-") as tmp:
        base = Path(tmp) / ROOTDIR
        base.mkdir()

        for name in APLICATIVO:
            (base / name).write_bytes((ROOT / name).read_bytes())
        for name in AUXILIARES:
            (base / name).write_bytes((HERE / name).read_bytes())
        (base / "icon.png").write_bytes(make_icon(64))
        (base / "icon-128.png").write_bytes(make_icon(128))
        (base / "opentube-mp3").chmod(0o755)

        with tarfile.open(DESTINO, "w:gz") as tar:
            for path in sorted(base.rglob("*")):
                if path.is_file():
                    add_file(tar, path, "%s/%s" % (ROOTDIR, path.name),
                             0o755 if path.name == "opentube-mp3" else 0o644)

    print("Tarball gerado: %s" % DESTINO)
    print("Tamanho: %.1f KB" % (DESTINO.stat().st_size / 1024))
    verify(DESTINO)


def verify(path):
    """Le o tarball de volta e confere os arquivos esperados pelo spec."""
    expected = (
        "main.py", "app.py", "downloader.py", "cli.py", "requirements.txt",
        "README.md", "LICENSE", "icon.ico", "icon.png", "icon-128.png",
        "opentube-mp3", "opentube-mp3.desktop",
    )
    with tarfile.open(path, "r:gz") as tar:
        names = tar.getnames()
        for name in expected:
            member = "%s/%s" % (ROOTDIR, name)
            assert member in names, "falta %s" % member
        assert tar.getmember("%s/opentube-mp3" % ROOTDIR).mode == 0o755
        for icon in ("icon.png", "icon-128.png"):
            data = tar.extractfile("%s/%s" % (ROOTDIR, icon)).read()
            assert data.startswith(b"\x89PNG\r\n\x1a\n"), "PNG invalido: %s" % icon
    print("Verificacao OK: %d arquivos em %s/" % (len(expected), ROOTDIR))


if __name__ == "__main__":
    build()
