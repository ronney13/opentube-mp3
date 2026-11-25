"""Ponto de entrada do OpenTube MP3.

Sem argumentos  -> abre a interface grafica.
Com argumentos  -> roda em modo linha de comando (ver cli.py).
"""

from __future__ import annotations

import sys


def main() -> None:
    if len(sys.argv) > 1:
        from cli import main as cli_main

        raise SystemExit(cli_main(sys.argv[1:]))

    from app import main as gui_main

    gui_main()


if __name__ == "__main__":
    main()
