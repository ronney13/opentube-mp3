"""Nucleo de download do OpenTube MP3.

Este arquivo e codigo original, escrito do zero. Ele nao copia nem deriva
codigo do 4K YouTube to MP3 (que e proprietario). Usa apenas componentes
de codigo aberto:

* yt-dlp -> localiza e baixa os streams (licenca Unlicense)
* FFmpeg -> extrai/converte o audio (licenca LGPL ou GPL, conforme o build)

O download roda em uma thread separada e comunica o progresso com a interface
atraves de uma fila (queue.Queue), para nunca travar a janela.
"""

from __future__ import annotations

import os
import queue
import shutil
import sys
import threading
from dataclasses import dataclass
from pathlib import Path

import yt_dlp


class CanceladoPeloUsuario(Exception):
    """Lancada de dentro do progress hook quando o usuario cancela."""


@dataclass
class ItemDownload:
    """Representa um link na fila de downloads."""

    url: str
    titulo: str = ""
    status: str = "Na fila"
    progresso: float = 0.0
    detalhes: str = ""
    arquivo: str | None = None
    erro: str | None = None


@dataclass
class OpcoesDownload:
    """Configuracoes escolhidas na interface."""

    pasta_saida: str
    formato: str = "mp3"  # mp3 | m4a | wav | ogg
    qualidade: str = "0"  # "0" = melhor (VBR); 320, 256, 192, 128...
    ffmpeg: str | None = None  # pasta ou exe do ffmpeg (None = usar PATH)
    sobrescrever: bool = False
    incluir_tags: bool = True  # grava metadados ID3/MP4 e capa do video


def _pastas_do_programa() -> list[Path]:
    """Pastas onde o ffmpeg pode ter sido instalado junto do programa."""
    pastas: list[Path] = []
    if getattr(sys, "frozen", False):  # rodando dentro do .exe (PyInstaller)
        pastas.append(Path(sys.executable).resolve().parent)
    pastas.append(Path(__file__).resolve().parent)
    return pastas


def verificar_ffmpeg() -> tuple[bool, str]:
    """Retorna (encontrado, caminho). Procura junto do programa e no PATH em todas as plataformas."""
    for pasta in _pastas_do_programa():
        for nome in ("ffmpeg.exe", "ffmpeg"):
            candidato = pasta / nome
            if candidato.is_file():
                return True, str(candidato)

    exe = shutil.which("ffmpeg")
    if exe:
        return True, exe

    # Pastas de instalacao tipicas do Windows. Fora dele essas variaveis nao
    # existem e os caminhos virariam relativos ao diretorio atual.
    if os.name == "nt":
        raizes = [
            Path(os.getenv("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages",
            Path(os.getenv("ProgramFiles", "")) / "ffmpeg" / "bin",
            Path(os.getenv("USERPROFILE", "")) / "ffmpeg" / "bin",
        ]
        for raiz in raizes:
            if raiz.is_dir():
                try:
                    for candidato in raiz.glob("**/ffmpeg.exe"):
                        if candidato.is_file():
                            return True, str(candidato)
                except (OSError, PermissionError):
                    continue
    return False, ""


def detectar_js_runtimes() -> dict:
    """Habilita automaticamente o JavaScript runtime disponivel para o YouTube.

    O yt-dlp usa isso para desafios anti-bot. Deno, Node e Bun sao suportados;
    se nenhum estiver instalado, mantemos o padrao (deno) por compatibilidade.
    Isso nao gera erro: o proprio yt-dlp usa {"deno": {}} como valor padrao e,
    quando o executavel nao existe, apenas avisa e segue sem esse runtime.
    """
    disponiveis = {
        nome: {} for nome in ("deno", "node", "bun") if shutil.which(nome)
    }
    return disponiveis or {"deno": {}}


def buscar_youtube(termo: str, limite: int = 10) -> list[dict]:
    """Pesquisa no YouTube sem baixar nada. Devolve titulo, URL e duracao."""
    consulta = f"ytsearch{limite}:{termo}"
    opcoes = {
        "quiet": True,
        "skip_download": True,
        "extract_flat": True,
        "noplaylist": True,
        "js_runtimes": detectar_js_runtimes(),
        # Evita que uma busca travada mantenha a thread viva para sempre.
        "socket_timeout": 30,
        "retries": 1,
        "fragment_retries": 1,
        "no_warnings": True,
    }
    with yt_dlp.YoutubeDL(opcoes) as ydl:
        info = ydl.extract_info(consulta, download=False)

    resultados: list[dict] = []
    for entrada in (info or {}).get("entries") or []:
        if not entrada:
            continue
        video_id = entrada.get("id")
        url = entrada.get("url") or (
            f"https://www.youtube.com/watch?v={video_id}" if video_id else ""
        )
        if not url:
            continue
        resultados.append(
            {
                "titulo": entrada.get("title") or "Sem titulo",
                "url": url,
                "duracao": entrada.get("duration"),
            }
        )
    return resultados


def _resumo_erro(exc: Exception) -> str:
    """Transforma erros brutos do yt-dlp em mensagens amigaveis em portugues."""
    texto = (str(exc) or exc.__class__.__name__).strip()
    lower = texto.lower()

    if "sign in to confirm" in lower or ("bot" in lower and "verify" in lower):
        return (
            "O YouTube pediu verificacao de bot. Atualize o yt-dlp "
            "(execute: py -3 -m pip install -U yt-dlp) e tente novamente."
        )
    if "ffmpeg" in lower or "ffprobe" in lower:
        return "FFmpeg nao encontrado. Instale o FFmpeg e reinicie o programa."
    if "unsupported url" in lower or "no extractor" in lower:
        return "Link nao suportado. Confira se a URL esta completa."
    if "private video" in lower or "video is unavailable" in lower:
        return "Video privado, removido ou indisponivel."
    if "http error 403" in lower or "http error 429" in lower:
        return "Acesso negado pelo site (403/429). Aguarde um pouco e tente de novo."

    return texto[:400] if len(texto) > 400 else texto


def _tamanho_humanizado(caminho: Path) -> str:
    """Retorna um tamanho legivel, ex.: '3,4 MB'."""
    try:
        bytes_ = caminho.stat().st_size
    except OSError:
        return ""
    for unidade in ("B", "KB", "MB", "GB"):
        if bytes_ < 1024 or unidade == "GB":
            return f"{bytes_:.0f} {unidade}".replace(".", ",")
        bytes_ /= 1024
    return ""


class GerenciadorDownload:
    """Executa os downloads em background e publica eventos numa fila."""

    def __init__(self, eventos: queue.Queue):
        self.eventos = eventos
        self.itens: list[ItemDownload] = []
        self._cancelar = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def ocupado(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def iniciar(self, urls: list[str], opcoes: OpcoesDownload) -> bool:
        """Inicia uma nova fila. Retorna False se ja houver download rodando."""
        if self.ocupado:
            return False

        self._cancelar.clear()
        self.itens = [ItemDownload(url=u.strip()) for u in urls if u.strip()]
        if not self.itens:
            return False

        self._thread = threading.Thread(
            target=self._executar,
            args=(opcoes,),
            name="OpenTubeMP3-Download",
            daemon=True,
        )
        self._thread.start()
        return True

    def cancelar(self) -> None:
        """Sinaliza cancelamento; o progress hook interrompe o download atual."""
        self._cancelar.set()
        self._emitir("log", "Cancelamento solicitado...")

    def _emitir(self, tipo: str, *dados: object) -> None:
        self.eventos.put((tipo, *dados))

    def _executar(self, opcoes: OpcoesDownload) -> None:
        total = len(self.itens)
        concluidos = 0
        self._emitir("inicio", total)

        for indice, item in enumerate(self.itens):
            if self._cancelar.is_set():
                item.status = "Cancelado"
                self._emitir("item", indice, item)
                continue

            try:
                self._processar(indice, item, opcoes)
                concluidos += 1
            except CanceladoPeloUsuario:
                item.status = "Cancelado"
                item.detalhes = "Cancelado pelo usuario"
                self._emitir("log", f"Cancelado: {item.titulo or item.url}")
            except Exception as exc:  # noqa: BLE001 - queremos continuar a fila
                item.status = "Erro"
                item.erro = str(exc)
                item.detalhes = _resumo_erro(exc)
                self._emitir("erro", indice, item.detalhes)
                self._emitir("log", f"Falhou: {item.titulo or item.url}")
            finally:
                self._emitir("item", indice, item)

        self._emitir("fim", concluidos, total)

    def _processar(self, indice: int, item: ItemDownload, opcoes: OpcoesDownload) -> None:
        pasta = Path(opcoes.pasta_saida).expanduser()
        pasta.mkdir(parents=True, exist_ok=True)
        extensao = opcoes.formato.lower()

        def progress_hook(d: dict) -> None:
            if self._cancelar.is_set():
                raise CanceladoPeloUsuario()

            estado = d.get("status")
            if estado == "downloading":
                percentual = str(d.get("_percent_str", "0%")).strip()
                try:
                    item.progresso = float(
                        percentual.replace("%", "").replace(",", ".")
                    )
                except ValueError:
                    item.progresso = 0.0
                item.status = "Baixando"
                item.detalhes = (
                    f"{percentual}  |  {d.get('_speed_str', '?')}  |  "
                    f"restante {d.get('_eta_str', '?')}"
                )
                self._emitir("item", indice, item)
            elif estado == "finished":
                item.status = "Convertendo..."
                item.progresso = 100.0
                item.detalhes = "Convertendo o audio com FFmpeg..."
                self._emitir("item", indice, item)

        # Ordem dos postprocessors e importante: extrair audio -> capa -> tags.
        postprocessors: list[dict] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": extensao,
                "preferredquality": opcoes.qualidade,
            }
        ]
        embutir_capa = opcoes.incluir_tags and extensao in ("mp3", "m4a", "ogg")
        if embutir_capa:
            postprocessors.append({"key": "EmbedThumbnail"})
        if opcoes.incluir_tags:
            postprocessors.append(
                {
                    "key": "FFmpegMetadata",
                    "add_metadata": True,
                    "add_chapters": True,
                }
            )

        ydl_opts: dict = {
            "format": "bestaudio/best",
            "outtmpl": str(pasta / "%(title)s.%(ext)s"),
            "postprocessors": postprocessors,
            "writethumbnail": embutir_capa,
            "progress_hooks": [progress_hook],
            "quiet": True,
            "noprogress": True,
            "no_warnings": False,
            "js_runtimes": detectar_js_runtimes(),
            "noplaylist": False,
            "lazy_playlist": True,
            "socket_timeout": 30,
            "retries": 3,
            "fragment_retries": 3,
            "overwrites": opcoes.sobrescrever,
        }
        if os.name == "nt":
            # Sanitiza nomes invalidos no Windows; no Linux isso so limitaria
            # os nomes de arquivo sem necessidade.
            ydl_opts["windowsfilenames"] = True
        # Se nao foi escolhido explicitamente, usa o ffmpeg encontrado ao lado
        # do executavel (instalador) ou o do PATH.
        local_ffmpeg = opcoes.ffmpeg
        if local_ffmpeg is None:
            encontrado, caminho = verificar_ffmpeg()
            local_ffmpeg = caminho if encontrado else None
        if local_ffmpeg:
            ydl_opts["ffmpeg_location"] = local_ffmpeg

        arquivos_antes = {p.name for p in pasta.iterdir() if p.is_file()}

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(item.url, download=False)
            if not info:
                raise RuntimeError("Nao foi possivel ler as informacoes do video.")

            titulo = info.get("title") or item.url
            if info.get("_type") == "playlist":
                entradas = info.get("entries")
                qtd = len(entradas) if entradas else 1
                titulo = f"{titulo} (playlist: {qtd} item(ns))"
                item.status = "Baixando playlist"
                item.detalhes = "A fila inteira sera baixada para a pasta."
            else:
                item.titulo = titulo
                item.status = "Baixando"
            item.titulo = titulo
            self._emitir("item", indice, item)

            ydl.download([item.url])

        arquivo = self._localizar_arquivo(pasta, extensao, arquivos_antes)
        item.progresso = 100.0
        item.status = "Concluido"
        item.arquivo = str(arquivo) if arquivo else None
        tamanho = f" ({_tamanho_humanizado(arquivo)})" if arquivo else ""
        item.detalhes = f"Salvo em {arquivo.name if arquivo else pasta}{tamanho}"
        self._emitir(
            "log", f"OK: {item.titulo} -> {arquivo.name if arquivo else '(arquivo nao localizado)'}"
        )

    @staticmethod
    def _localizar_arquivo(
        pasta: Path, extensao: str, nomes_antes: set[str]
    ) -> Path | None:
        """Acha o arquivo gerado, priorizando os criados nesta rodada."""
        candidatos = [
            p
            for p in pasta.iterdir()
            if p.is_file() and p.suffix.lower() == f".{extensao}"
        ]
        novos = [p for p in candidatos if p.name not in nomes_antes]
        alvo = novos or candidatos
        if not alvo:
            return None
        return max(alvo, key=lambda p: p.stat().st_mtime)
