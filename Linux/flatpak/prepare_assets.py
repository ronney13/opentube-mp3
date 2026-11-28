#!/usr/bin/env python3
"""Gera os icones PNG e copia o codigo usado pelo manifesto Flatpak."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from build_deb import make_icon  # noqa: E402

ROOT = HERE.parent.parent

DESTINO = HERE / "com.opentubemp3.OpenTubeMP3.png"
DESTINO.write_bytes(make_icon(128))
print("Icone gerado:", DESTINO, "(%d bytes)" % DESTINO.stat().st_size)

(HERE / "icon.png").write_bytes(make_icon(64))

# Copia o codigo-fonte para dentro da pasta do Flatpak (o manifesto so le
# arquivos locais; assim o projeto Flatpak fica independente do resto).
for name in ("main.py", "app.py", "downloader.py", "cli.py", "icon.ico", "LICENSE"):
    source = ROOT / name
    (HERE / name).write_bytes(source.read_bytes())
print("Codigo-fonte copiado para", HERE)
