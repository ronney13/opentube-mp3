"""Gera icon.ico sem depender de bibliotecas externas.

Desenha um quadrado verde arredondado com uma nota musical branca e salva
no formato ICO (32x32, 32 bits com alpha). Rode com:
    py -3 make_icon.py
"""

from __future__ import annotations

import struct
from pathlib import Path

TAMANHO = 32
VERDE = (34, 197, 94, 255)
BRANCO = (255, 255, 255, 255)
TRANSPARENTE = (0, 0, 0, 0)


def _retangulo_arredondado(x: int, y: int, raio: int = 7) -> bool:
    cx = min(max(x, raio), TAMANHO - 1 - raio)
    cy = min(max(y, raio), TAMANHO - 1 - raio)
    return (x - cx) ** 2 + (y - cy) ** 2 <= raio**2


def _elipse(x: int, y: int, cx: float, cy: float, rx: float, ry: float) -> bool:
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1


def _triangulo(x: int, y: int, a: tuple, b: tuple, c: tuple) -> bool:
    def sinal(p1: tuple, p2: tuple, p3: tuple) -> float:
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])

    p = (x + 0.5, y + 0.5)
    d1, d2, d3 = sinal(p, a, b), sinal(p, b, c), sinal(p, c, a)
    return (d1 >= 0 and d2 >= 0 and d3 >= 0) or (d1 <= 0 and d2 <= 0 and d3 <= 0)


def gerar(caminho: str | Path = "icon.ico") -> Path:
    """Cria o arquivo ICO e devolve o caminho."""
    destino = Path(caminho)

    pixels: list[list[tuple[int, int, int, int]]] = []
    for y in range(TAMANHO):
        linha: list[tuple[int, int, int, int]] = []
        for x in range(TAMANHO):
            cor = TRANSPARENTE
            if _retangulo_arredondado(x, y):
                cor = VERDE
                nota = (
                    _elipse(x, y, 11, 23, 4.5, 3.2)
                    or (14 <= x <= 16 and 8 <= y <= 23)
                    or _triangulo(x, y, (16, 8), (25, 11), (16, 15))
                )
                if nota:
                    cor = BRANCO
            linha.append(cor)
        pixels.append(linha)

    # XOR bitmap: BGRA, linhas de baixo para cima.
    xor = bytearray()
    for y in range(TAMANHO - 1, -1, -1):
        for x in range(TAMANHO):
            r, g, b, a = pixels[y][x]
            xor += bytes((b, g, r, a))

    # AND mask (opaca): 32 linhas x 4 bytes.
    mascara = bytes(TAMANHO * 4)

    cabecalho_bmp = struct.pack(
        "<IiiHHIIiiII", 40, TAMANHO, TAMANHO * 2, 1, 32, 0, 0, 0, 0, 0, 0
    )
    imagem = cabecalho_bmp + bytes(xor) + mascara

    ico = struct.pack("<HHH", 0, 1, 1)
    ico += struct.pack(
        "<BBBBHHII", TAMANHO, TAMANHO, 0, 0, 1, 32, len(imagem), 6 + 16
    )
    ico += imagem

    destino.write_bytes(ico)
    return destino


if __name__ == "__main__":
    print(f"Icone gerado: {gerar()}")
