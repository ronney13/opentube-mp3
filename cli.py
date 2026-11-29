"""Modo linha de comando, util para automacao e para testar sem abrir a GUI.

Exemplo:
    python main.py "https://www.youtube.com/watch?v=..." -o "C:\\Musicas" -f mp3 -q 192
"""

from __future__ import annotations

import argparse
import queue
import sys
from pathlib import Path

from downloader import GerenciadorDownload, OpcoesDownload


def main(argv: list[str] | None = None) -> int:
    analisador = argparse.ArgumentParser(
        prog="OpenTube MP3",
        description="Baixa o audio de links em MP3, M4A, WAV ou OGG.",
    )
    analisador.add_argument(
        "--version", action="version", version="OpenTube MP3 1.1.2"
    )
    analisador.add_argument("urls", nargs="+", help="um ou mais links")
    analisador.add_argument(
        "-o", "--output", default=str(Path.home() / "Music"), help="pasta de saida"
    )
    analisador.add_argument(
        "-f",
        "--format",
        default="mp3",
        choices=["mp3", "m4a", "wav", "ogg"],
        help="formato de audio (padrao: mp3)",
    )
    analisador.add_argument(
        "-q",
        "--quality",
        default="0",
        choices=["0", "320", "256", "192", "128"],
        help="qualidade: 0 = melhor, ou 320/256/192/128",
    )
    analisador.add_argument(
        "--sem-tags", action="store_true", help="nao grava tags ID3 nem capa"
    )
    args = analisador.parse_args(argv)

    eventos: queue.Queue = queue.Queue()
    gerenciador = GerenciadorDownload(eventos)
    if not gerenciador.iniciar(
        args.urls,
        OpcoesDownload(
            pasta_saida=str(Path(args.output).expanduser()),
            formato=args.format,
            qualidade=args.quality,
            incluir_tags=not args.sem_tags,
        ),
    ):
        print("Erro: nao foi possivel iniciar os downloads.", file=sys.stderr)
        return 1

    falhas = 0
    while gerenciador.ocupado or not eventos.empty():
        try:
            tipo, *dados = eventos.get(timeout=0.2)
        except queue.Empty:
            continue

        if tipo == "inicio":
            print(f"Baixando {dados[0]} item(ns)...")
        elif tipo == "item":
            item = dados[1]
            if item.status == "Concluido":
                print(f"[OK] {item.titulo} -> {item.arquivo}")
            elif item.status == "Erro":
                falhas += 1
                print(f"[ERRO] {item.titulo}: {item.detalhes}", file=sys.stderr)
        elif tipo == "erro":
            print(f"  detalhe: {dados[1]}", file=sys.stderr)
        elif tipo == "fim":
            print(f"Fim: {dados[0]}/{dados[1]} concluidos.")

    # Scripts de automacao precisam saber quando algum item falhou.
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main())
