#!/usr/bin/env python3
"""Gera um pacote .deb para Ubuntu/Debian sem precisar de dpkg-deb.

Um .deb e um arquivo ar com tres membros: debian-binary, control.tar.xz e
data.tar.xz. Este script monta esses tres membros usando apenas a biblioteca
padrao do Python, entao funciona mesmo rodando no Windows.

Uso:
    python Linux\\build_deb.py
"""

import hashlib
import io
import struct
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "Installer" / "output"
PACKAGE = "opentube-mp3"
VERSION = "1.1.0"
ARCHITECTURE = "all"  # codigo Python puro: serve para amd64, arm64, etc.
DESTINO = OUTPUT / ("%s_%s_%s.deb" % (PACKAGE, VERSION, ARCHITECTURE))

CONTROL = """Package: {package}
Version: {version}
Section: sound
Priority: optional
Architecture: {arch}
Depends: python3 (>= 3.8), python3-tk, ffmpeg, yt-dlp
Installed-Size: {size}
Maintainer: OpenTube MP3 <opentube-mp3@example.com>
Description: Downloader e conversor de audio com temas claro e escuro
 OpenTube MP3 baixa o audio de sites compativeis com yt-dlp e converte para
 MP3, M4A, WAV ou OGG, com playlists, fila de downloads, tags ID3 e capa,
 busca integrada e interface em portugues.
"""

LAUNCHER = """#!/bin/sh
# OpenTube MP3 - instalado pelo pacote .deb
exec /usr/bin/python3 /usr/share/opentube-mp3/main.py "$@"
"""

DESKTOP = """[Desktop Entry]
Version=1.0
Type=Application
Name=OpenTube MP3
GenericName=Audio Converter
Comment=Baixa e converte audio de videos em MP3, M4A, WAV ou OGG
Exec=/usr/bin/opentube-mp3 %U
Icon=opentube-mp3
Terminal=false
Categories=AudioVideo;Audio;Network;
StartupNotify=true
"""

COPYRIGHT = """OpenTube MP3
Copyright (c) 2026 OpenTube MP3 contributors

""" + (ROOT / "LICENSE").read_text(encoding="utf-8")

POSTINST = """#!/bin/sh
set -e
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q /usr/share/icons/hicolor >/dev/null 2>&1 || true
fi
exit 0
"""


def write(path, content, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)
    path.chmod(mode)


def make_icon(size=64):
    """Cria um PNG RGBA: circulo roxo com um fone de ouvido branco.

    Desenho puro Python (sem Pillow): cada pixel e amostrado 3x3 para bordas
    suaves. O fundo permanece totalmente transparente.
    """
    import zlib

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    purple = (124, 77, 255)     # roxo do circulo
    white = (255, 255, 255)     # fone de ouvido
    slit = (88, 46, 186)        # detalhe interno das copas
    samples = 3
    half = (size - 1) / 2.0
    radius = size / 2.0
    raw = bytearray()

    for y in range(size):
        raw.append(0)  # filtro PNG "None"
        for x in range(size):
            total = [0, 0, 0, 0]
            hits = 0
            for sy in range(samples):
                for sx in range(samples):
                    nx = (x + (sx + 0.5) / samples - half) / radius
                    ny = (y + (sy + 0.5) / samples - half) / radius
                    if nx * nx + ny * ny > 0.92 ** 2:
                        continue
                    color = purple
                    # arco superior do fone (faixa circular)
                    band = nx * nx + (ny - 0.02) ** 2
                    if 0.47 ** 2 <= band <= 0.66 ** 2 and ny <= 0.14:
                        color = white
                    # copas esquerda e direita + hastes
                    for sign in (-1, 1):
                        ex = sign * 0.54
                        cup = ((nx - ex) / 0.17) ** 2 + ((ny - 0.30) / 0.28) ** 2
                        if cup <= 1:
                            color = white
                            inner = ((nx - ex) / 0.06) ** 2 + ((ny - 0.30) / 0.17) ** 2
                            if inner <= 1:
                                color = slit
                        if 0.48 <= abs(nx) <= 0.60 and -0.02 <= ny <= 0.16:
                            color = white
                    for channel in range(3):
                        total[channel] += color[channel]
                    total[3] += 255
                    hits += 1
            if hits:
                raw.extend(bytes(value // hits for value in total))
            else:
                raw.extend((0, 0, 0, 0))

    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", header) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def tar_member(tar, path, arcname, mode):
    info = tarfile.TarInfo(arcname)
    info.size = path.stat().st_size
    info.mode = mode
    info.mtime = 0
    info.uid = info.gid = 0
    info.uname = info.gname = "root"
    info.type = tarfile.REGTYPE
    with open(path, "rb") as handle:
        tar.addfile(info, handle)


def ar_member(name, data, mode=0o100644):
    # O formato Debian usa "/" no fim dos nomes curtos, como o GNU ar.
    # O campo de modo e octal e inclui o bit de tipo de arquivo regular
    # (100644), como o GNU ar/dpkg-deb geram.
    header = (
        (name + "/").ljust(16) +
        "0".ljust(12) +          # mtime
        "0".ljust(6) +           # uid
        "0".ljust(6) +           # gid
        format(mode, "06o").ljust(8) +
        str(len(data)).ljust(10) +
        "`\n"
    ).encode("ascii")
    if len(data) % 2:
        data += b"\n"
    return header + data


def build():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="opentube-mp3-deb-") as tmp:
        stage = Path(tmp)
        data_dir = stage / "data"
        control_dir = stage / "control"
        app_dir = data_dir / "usr/share/opentube-mp3"
        app_dir.mkdir(parents=True)
        control_dir.mkdir()

        # Arquivos do aplicativo (copiados sem alteracao do projeto raiz).
        for name in ("main.py", "app.py", "downloader.py", "cli.py"):
            source = ROOT / name
            (app_dir / name).write_bytes(source.read_bytes())
        (app_dir / "icon.ico").write_bytes((ROOT / "icon.ico").read_bytes())
        (app_dir / "icon.png").write_bytes(make_icon(64))
        (app_dir / "requirements.txt").write_bytes(
            (ROOT / "requirements.txt").read_bytes())

        # Comandos, atalho e icones.
        write(data_dir / "usr/bin/opentube-mp3", LAUNCHER, 0o755)
        write(data_dir / "usr/share/applications/opentube-mp3.desktop", DESKTOP)
        (data_dir / "usr/share/pixmaps").mkdir(parents=True, exist_ok=True)
        (data_dir / "usr/share/pixmaps/opentube-mp3.png").write_bytes(make_icon(64))
        hicolor = data_dir / "usr/share/icons/hicolor/64x64/apps/opentube-mp3.png"
        hicolor.parent.mkdir(parents=True, exist_ok=True)
        hicolor.write_bytes(make_icon(64))
        write(data_dir / "usr/share/doc/opentube-mp3/copyright", COPYRIGHT)

        # Arquivos de controle.
        data_files = sorted(
            path for path in data_dir.rglob("*") if path.is_file()
        )
        installed_size = sum(path.stat().st_size for path in data_files) // 1024 + 8
        (control_dir / "control").write_text(
            CONTROL.format(package=PACKAGE, version=VERSION,
                           arch=ARCHITECTURE, size=installed_size),
            encoding="utf-8", newline="\n",
        )
        md5_lines = []
        for path in data_files:
            relative = path.relative_to(data_dir).as_posix()
            digest = hashlib.md5(path.read_bytes()).hexdigest()
            md5_lines.append("%s  %s\n" % (digest, relative))
        (control_dir / "md5sums").write_text("".join(md5_lines),
                                             encoding="utf-8", newline="\n")
        write(control_dir / "postinst", POSTINST, 0o755)

        def pack_tar(folder, destination):
            with tarfile.open(destination, "w:xz") as tar:
                for path in sorted(folder.rglob("*")):
                    if path.is_file():
                        executable = path.name in ("postinst", "opentube-mp3")
                        tar_member(tar, path, path.relative_to(folder).as_posix(),
                                   0o755 if executable else 0o644)

        control_tar = stage / "control.tar.xz"
        data_tar = stage / "data.tar.xz"
        pack_tar(control_dir, control_tar)
        pack_tar(data_dir, data_tar)

        with open(DESTINO, "wb") as package:
            package.write(b"!<arch>\n")
            package.write(ar_member("debian-binary", b"2.0\n"))
            package.write(ar_member("control.tar.xz", control_tar.read_bytes()))
            package.write(ar_member("data.tar.xz", data_tar.read_bytes()))

    print("Pacote gerado: %s" % DESTINO)
    print("Tamanho: %.1f KB" % (DESTINO.stat().st_size / 1024))
    verify(DESTINO)


def verify(path):
    """Le o .deb de volta e confere a estrutura basica."""
    raw = path.read_bytes()
    assert raw.startswith(b"!<arch>\n"), "cabecalho ar invalido"
    offset = 8
    members = {}
    while offset < len(raw):
        header = raw[offset:offset + 60]
        assert len(header) == 60 and header[58:60] == b"`\n", "cabecalho ar invalido"
        name = header[:16].decode("ascii").strip().rstrip("/")
        size = int(header[48:58].decode("ascii").strip())
        data = raw[offset + 60:offset + 60 + size]
        members[name] = data
        offset += 60 + size + (size % 2)
    assert set(members) == {"debian-binary", "control.tar.xz", "data.tar.xz"}, members
    assert members["debian-binary"] == b"2.0\n"

    with tarfile.open(fileobj=io.BytesIO(members["control.tar.xz"]), mode="r:xz") as tar:
        names = tar.getnames()
        assert "control" in names and "postinst" in names, names
        control = tar.extractfile("control").read().decode("utf-8")
        assert "Package: opentube-mp3" in control
        assert "Version: 1.1.0" in control
        assert "Architecture: all" in control
        assert "Depends: python3 (>= 3.8), python3-tk, ffmpeg, yt-dlp" in control
        assert tar.getmember("postinst").mode == 0o755

    with tarfile.open(fileobj=io.BytesIO(members["data.tar.xz"]), mode="r:xz") as tar:
        names = tar.getnames()
        for expected in (
            "usr/bin/opentube-mp3",
            "usr/share/opentube-mp3/main.py",
            "usr/share/opentube-mp3/app.py",
            "usr/share/opentube-mp3/downloader.py",
            "usr/share/opentube-mp3/cli.py",
            "usr/share/opentube-mp3/icon.ico",
            "usr/share/opentube-mp3/icon.png",
            "usr/share/opentube-mp3/requirements.txt",
            "usr/share/applications/opentube-mp3.desktop",
            "usr/share/pixmaps/opentube-mp3.png",
            "usr/share/icons/hicolor/64x64/apps/opentube-mp3.png",
            "usr/share/doc/opentube-mp3/copyright",
        ):
            assert expected in names, "falta %s" % expected
        for name in names:
            member = tar.getmember(name)
            assert not name.startswith("/") and ".." not in name.split("/"), name
            assert member.isfile(), "entrada nao regular no data.tar: %s" % name
        assert tar.getmember("usr/bin/opentube-mp3").mode == 0o755
        assert tar.getmember("usr/share/opentube-mp3/main.py").mode == 0o644

        # md5sums deve cobrir exatamente os arquivos do data.tar.xz.
        with tarfile.open(fileobj=io.BytesIO(members["control.tar.xz"]),
                          mode="r:xz") as control_tar:
            md5sums = control_tar.extractfile("md5sums").read().decode("utf-8")
        linhas = [linha.split("  ", 1) for linha in md5sums.splitlines()]
        assert len(linhas) == len(names), (len(linhas), len(names))
        assert {nome for _, nome in linhas} == set(names)
        for digest, nome in linhas:
            assert len(digest) == 32, digest
            assert hashlib.md5(tar.extractfile(nome).read()).hexdigest() == digest, nome
    print("Verificacao OK: ar + control.tar.xz + data.tar.xz + md5sums")
    print("Membros:", ", ".join(sorted(members)))


if __name__ == "__main__":
    build()
