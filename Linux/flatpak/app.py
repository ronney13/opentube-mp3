"""Interface grafica do OpenTube MP3.

Feita com Tkinter, que ja vem embutido no Python. Nenhum framework pago,
nenhuma dependencia de interface: apenas codigo aberto.
"""

from __future__ import annotations

import ctypes
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

import yt_dlp

from downloader import (
    CanceladoPeloUsuario,  # noqa: F401 - reexportado para quem importar
    GerenciadorDownload,
    ItemDownload,
    OpcoesDownload,
    buscar_youtube,
    verificar_ffmpeg,
)

APP_NOME = "OpenTube MP3"
VERSAO = "1.1.1"


def _pasta_config() -> Path:
    """%APPDATA% no Windows e XDG_CONFIG_HOME (~/.config) nas demais plataformas."""
    if os.name == "nt":
        base = os.getenv("APPDATA") or (Path.home() / "AppData" / "Roaming")
    else:
        base = os.getenv("XDG_CONFIG_HOME") or (Path.home() / ".config")
    return Path(base) / "OpenTubeMP3"


ARQUIVO_CONFIG = _pasta_config() / "settings.json"
CONFIG_LEGADO = Path.home() / "OpenTubeMP3" / "settings.json"

FORMATOS = ["MP3", "M4A", "WAV", "OGG"]
QUALIDADES = [
    ("Melhor qualidade (VBR)", "0"),
    ("320 kbps", "320"),
    ("256 kbps", "256"),
    ("192 kbps", "192"),
    ("128 kbps", "128"),
]

FUNDO = "#f3f5f9"
CABECALHO = "#1f2937"
VERDE = "#16a34a"
VERDE_CLARO = "#dcfce7"

FONTE = "Segoe UI"
FONTE_MONO = "Consolas"

# Paletas dos temas. Mesmas chaves nos dois modos para simplificar a troca.
TEMAS: dict[str, dict[str, str]] = {
    "claro": {
        "fundo": "#f3f5f9",
        "cabecalho": "#1f2937",
        "texto": "#1f2937",
        "texto_secundario": "#6b7280",
        "texto_no_cabecalho": "#ffffff",
        "subtitulo": "#9ca3af",
        "entrada": "#ffffff",
        "borda": "#cbd5e1",
        "botao": "#e5e7eb",
        "botao_hover": "#d1d5db",
        "cabecalho_tabela": "#e2e8f0",
        "verde": "#16a34a",
        "verde_hover": "#12833c",
        "sucesso": "#15803d",
        "erro": "#dc2626",
        "ativo": "#1d4ed8",
        "acento": "#4f46e5",
        "acento_hover": "#4338ca",
        "acento_texto": "#ffffff",
        "superficie": "#ffffff",
        "linha": "#e2e8f0",
        "selecao": "#e0e7ff",
        "faixa": "#f8fafc",
    },
    "escuro": {
        "fundo": "#1b1f27",
        "cabecalho": "#0b1120",
        "texto": "#e5e7eb",
        "texto_secundario": "#94a3b8",
        "texto_no_cabecalho": "#f8fafc",
        "subtitulo": "#94a3b8",
        "entrada": "#252b36",
        "borda": "#3f4a5a",
        "botao": "#313a48",
        "botao_hover": "#465266",
        "cabecalho_tabela": "#2b3441",
        "verde": "#22c55e",
        "verde_hover": "#16a34a",
        "sucesso": "#4ade80",
        "erro": "#f87171",
        "ativo": "#60a5fa",
        "acento": "#6366f1",
        "acento_hover": "#818cf8",
        "acento_texto": "#ffffff",
        "superficie": "#232a35",
        "linha": "#334155",
        "selecao": "#312e81",
        "faixa": "#232b38",
    },
}


class App(tk.Tk):
    """Janela principal."""

    def __init__(self) -> None:
        super().__init__()
        self._ajustar_dpi()
        self.title(f"{APP_NOME}  v{VERSAO}")
        self.geometry("980x860")
        self.minsize(880, 720)
        self.configure(bg=FUNDO)

        self.eventos: queue.Queue = queue.Queue()
        self.gerenciador = GerenciadorDownload(self.eventos)
        # Nao usar "config": o nome ja e um metodo de tk.Tk.
        self.preferencias = self._carregar_config()

        self.tema = "claro"
        self._construir_ui()
        self._aplicar_tema(self.preferencias.get("tema", "claro"))
        self._definir_icone()
        self._aplicar_config()
        self._checar_ambiente()

        self.after(100, self._processar_eventos)
        self.protocol("WM_DELETE_WINDOW", self._ao_fechar)

    # ------------------------------------------------------------------ setup

    def _definir_icone(self) -> None:
        """Usa icon.ico na janela (e no atalho). Falha silenciosa e opcional."""
        try:
            base = getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)
            caminho = Path(base) / "icon.ico"
            if caminho.exists():
                self.iconbitmap(str(caminho))
        except (tk.TclError, OSError):
            pass

    @staticmethod
    def _ajustar_dpi() -> None:
        """Texto mais nitido em telas Windows com escala > 100%."""
        if sys.platform == "win32":
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                pass

    @staticmethod
    def _carregar_config() -> dict:
        # O caminho legado e lido para nao perder preferencias de versoes
        # anteriores em Linux/macOS, onde as configuracoes ficavam em ~/.
        caminhos = (ARQUIVO_CONFIG, CONFIG_LEGADO)
        for caminho in dict.fromkeys(caminhos):
            try:
                dados = json.loads(caminho.read_text(encoding="utf-8"))
                if isinstance(dados, dict):
                    return dados
            except (OSError, ValueError):
                continue
        return {}

    def _salvar_config(self) -> None:
        dados = {
            "pasta": self.var_pasta.get().strip(),
            "formato": self.cmb_formato.get(),
            "qualidade": self.cmb_qualidade.current(),
            "tags": self.var_tags.get(),
            "tema": self.tema,
        }
        try:
            ARQUIVO_CONFIG.parent.mkdir(parents=True, exist_ok=True)
            ARQUIVO_CONFIG.write_text(json.dumps(dados, indent=2), encoding="utf-8")
        except OSError:
            pass  # configuracao e opcional

    def _aplicar_config(self) -> None:
        pasta = self.preferencias.get("pasta") or str(Path.home() / "Music")
        self.var_pasta.set(pasta)

        formato = str(self.preferencias.get("formato", "MP3")).upper()
        self.cmb_formato.current(FORMATOS.index(formato) if formato in FORMATOS else 0)

        indice = self.preferencias.get("qualidade", 0)
        if not isinstance(indice, int) or not 0 <= indice < len(QUALIDADES):
            indice = 0
        self.cmb_qualidade.current(indice)

        self.var_tags.set(bool(self.preferencias.get("tags", True)))

    # ------------------------------------------------------------------ temas

    def _aplicar_tema(self, nome: str) -> None:
        """Aplica a paleta escolhida em todos os widgets (ttk e tk)."""
        if nome not in TEMAS:
            nome = "claro"
        self.tema = nome
        t = TEMAS[nome]

        # "clam" e o unico tema ttk que permite recolorir todos os widgets.
        # Reaproveita o estilo e so troca o tema quando necessario: trocar
        # themes repetidamente refaz a configuracao de todos os widgets ttk.
        estilo = getattr(self, "_estilo", None)
        if estilo is None:
            estilo = self._estilo = ttk.Style(self)
        if estilo.theme_use() != "clam":
            try:
                estilo.theme_use("clam")
            except tk.TclError:
                pass

        estilo.configure("TFrame", background=t["fundo"])
        estilo.configure(
            "TLabel", background=t["fundo"], foreground=t["texto"],
            font=(FONTE, 10),
        )
        estilo.configure(
            "TLabelframe",
            background=t["fundo"],
            foreground=t["texto"],
            bordercolor=t["linha"],
            relief="flat",
            borderwidth=1,
        )
        estilo.configure(
            "TLabelframe.Label",
            background=t["fundo"],
            foreground=t["acento"],
            font=(FONTE, 10, "bold"),
        )
        estilo.configure(
            "TButton",
            background=t["botao"],
            foreground=t["texto"],
            bordercolor=t["borda"],
            focuscolor=t["acento"],
            padding=(12, 6),
            relief="flat",
            font=(FONTE, 10),
        )
        estilo.map(
            "TButton",
            background=[("active", t["botao_hover"])],
            foreground=[("disabled", t["texto_secundario"])],
        )
        # Botao de destaque usado em Buscar/Colar.
        estilo.configure(
            "Accent.TButton",
            background=t["acento"],
            foreground=t["acento_texto"],
            bordercolor=t["acento"],
            focuscolor=t["acento"],
            padding=(14, 7),
            relief="flat",
            font=(FONTE, 10, "bold"),
        )
        estilo.map(
            "Accent.TButton",
            background=[("active", t["acento_hover"])],
            foreground=[("disabled", t["texto_secundario"])],
        )
        estilo.configure(
            "TEntry",
            fieldbackground=t["entrada"],
            foreground=t["texto"],
            insertcolor=t["texto"],
            bordercolor=t["borda"],
            padding=(8, 6),
            font=(FONTE, 10),
        )
        estilo.configure(
            "TCombobox",
            fieldbackground=t["entrada"],
            foreground=t["texto"],
            background=t["botao"],
            bordercolor=t["borda"],
            insertcolor=t["texto"],
            arrowcolor=t["texto"],
            padding=(6, 4),
            font=(FONTE, 10),
        )
        estilo.map(
            "TCombobox",
            fieldbackground=[("readonly", t["entrada"])],
            foreground=[("readonly", t["texto"])],
        )
        estilo.configure(
            "TCheckbutton",
            background=t["fundo"],
            foreground=t["texto"],
            indicatorcolor=t["entrada"],
            font=(FONTE, 10),
        )
        estilo.configure(
            "Treeview",
            background=t["entrada"],
            fieldbackground=t["entrada"],
            foreground=t["texto"],
            bordercolor=t["linha"],
            rowheight=28,
            font=(FONTE, 9),
        )
        estilo.configure(
            "Treeview.Heading",
            background=t["cabecalho_tabela"],
            foreground=t["texto"],
            bordercolor=t["linha"],
            relief="flat",
            padding=(6, 8),
            font=(FONTE, 9, "bold"),
        )
        estilo.map(
            "Treeview.Heading", background=[("active", t["cabecalho_tabela"])]
        )
        estilo.configure(
            "TProgressbar",
            background=t["acento"],
            troughcolor=t["entrada"],
            bordercolor=t["linha"],
            lightcolor=t["acento"],
            darkcolor=t["acento"],
        )
        estilo.configure(
            "Vertical.TScrollbar",
            background=t["botao"],
            troughcolor=t["fundo"],
            bordercolor=t["borda"],
            arrowcolor=t["texto"],
        )

        # Widgets tk puros (nao sao afetados pelo ttk.Style).
        self.configure(bg=t["fundo"])
        self.cabecalho.config(bg=t["cabecalho"])
        self.barra_marca.config(bg=t["acento"])
        self.linha_acento.config(bg=t["acento"])
        self.lbl_titulo.config(
            bg=t["cabecalho"], fg=t["texto_no_cabecalho"], font=(FONTE, 20, "bold")
        )
        self.lbl_subtitulo.config(
            bg=t["cabecalho"], fg=t["subtitulo"], font=(FONTE, 10)
        )
        self.btn_tema.config(
            text="☀ Claro" if nome == "escuro" else "☾ Escuro",
            bg=t["acento"],
            activebackground=t["acento_hover"],
            fg=t["acento_texto"],
            activeforeground=t["acento_texto"],
            font=(FONTE, 9, "bold"),
            highlightthickness=0,
        )
        self.txt_urls.config(
            bg=t["entrada"],
            fg=t["texto"],
            insertbackground=t["acento"],
            highlightbackground=t["borda"],
            highlightcolor=t["acento"],
            highlightthickness=1,
            selectbackground=t["selecao"],
            font=(FONTE_MONO, 10),
        )
        self.lbl_dica_links.config(foreground=t["texto_secundario"], font=(FONTE, 9))
        self.lbl_dica_busca.config(foreground=t["texto_secundario"], font=(FONTE, 9))
        self.btn_baixar.config(
            bg=t["acento"],
            fg=t["acento_texto"],
            activebackground=t["acento_hover"],
            activeforeground=t["acento_texto"],
            font=(FONTE, 11, "bold"),
            highlightthickness=0,
        )
        self.lbl_status.config(
            bg=t["fundo"], fg=t["texto_secundario"], font=(FONTE, 9, "bold")
        )
        self.log.config(
            bg=t["entrada"],
            fg=t["texto"],
            insertbackground=t["acento"],
            selectbackground=t["selecao"],
            font=(FONTE_MONO, 9),
            highlightthickness=0,
        )
        self.log.tag_configure("erro", foreground=t["erro"])
        self.log.tag_configure("ok", foreground=t["sucesso"])
        self.log.tag_configure("aviso", foreground="#fbbf24" if nome == "escuro" else "#b45309")
        self.tree.tag_configure("ok", foreground=t["sucesso"])
        self.tree.tag_configure("erro", foreground=t["erro"])
        self.tree.tag_configure("ativo", foreground=t["ativo"])
        self.tree.tag_configure("faixa", background=t["faixa"])
        self.tree_busca.tag_configure("faixa", background=t["faixa"])
        self.rodape.config(bg=t["fundo"])
        self.lbl_rodape.config(
            bg=t["fundo"], fg=t["texto_secundario"], font=(FONTE, 8)
        )

        self._titulo_escuro(nome == "escuro")

    def _alternar_tema(self) -> None:
        """Alterna claro/escuro e guarda a preferencia."""
        self._aplicar_tema("escuro" if self.tema == "claro" else "claro")
        self._salvar_config()

    def _titulo_escuro(self, escuro: bool) -> None:
        """Deixa a barra de titulo do Windows escura junto com o tema."""
        if sys.platform != "win32":
            return
        try:
            hwnd = int(self.winfo_id())
            valor = ctypes.c_int(1 if escuro else 0)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                ctypes.c_void_p(hwnd), 20, ctypes.byref(valor), ctypes.sizeof(valor)
            )
        except Exception:
            pass  # recurso opcional (Windows 10 1903+)

    # --------------------------------------------------------------------- UI

    @staticmethod
    def _card(parent, titulo: str) -> ttk.LabelFrame:
        """Cartao padrao usado para organizar as secoes da janela."""
        return ttk.LabelFrame(parent, text=f"  {titulo}  ", padding=12)

    def _construir_ui(self) -> None:
        # O estilo ttk e configurado por _aplicar_tema() (claro/escuro).

        # --- cabecalho
        self.cabecalho = tk.Frame(self, bg=CABECALHO, height=88)
        self.cabecalho.pack(fill="x")
        self.cabecalho.pack_propagate(False)

        self.barra_marca = tk.Frame(self.cabecalho, bg="#4f46e5", width=6)
        self.barra_marca.pack(side="left", fill="y")

        titulo_box = tk.Frame(self.cabecalho, bg=CABECALHO)
        titulo_box.pack(side="left", padx=(16, 0))
        self.lbl_titulo = tk.Label(
            titulo_box,
            text="♪  OpenTube MP3",
            bg=CABECALHO,
            fg="white",
            font=(FONTE, 20, "bold"),
        )
        self.lbl_titulo.pack(anchor="w", pady=(18, 0))
        self.lbl_subtitulo = tk.Label(
            titulo_box,
            text="conversor de áudio  •  100% gratuito e open source",
            bg=CABECALHO,
            fg="#9ca3af",
            font=(FONTE, 10),
        )
        self.lbl_subtitulo.pack(anchor="w", pady=(2, 0))

        self.btn_tema = tk.Button(
            self.cabecalho,
            text="☾ Escuro",
            command=self._alternar_tema,
            bg="#4f46e5",
            fg="#ffffff",
            activebackground="#4338ca",
            activeforeground="#ffffff",
            relief="flat",
            font=(FONTE, 9, "bold"),
            padx=12,
            pady=6,
            cursor="hand2",
            highlightthickness=0,
        )
        self.btn_tema.pack(side="right", padx=18)

        self.linha_acento = tk.Frame(self, bg="#4f46e5", height=3)
        self.linha_acento.pack(fill="x")

        # --- corpo: duas colunas e painel inferior redimensionavel
        frm_principal = ttk.Frame(self, padding=(14, 10, 14, 6))
        frm_principal.pack(fill="both", expand=True)
        frm_principal.columnconfigure(0, weight=3)
        frm_principal.columnconfigure(1, weight=2)
        frm_principal.rowconfigure(1, weight=1)
        frm_principal.rowconfigure(2, weight=2)

        col_esq = ttk.Frame(frm_principal)
        col_esq.grid(row=0, column=0, rowspan=2, sticky="nsew")
        col_esq.columnconfigure(0, weight=1)
        col_esq.rowconfigure(1, weight=1)

        col_dir = ttk.Frame(frm_principal)
        col_dir.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(12, 0))
        col_dir.columnconfigure(0, weight=1)
        col_dir.rowconfigure(1, weight=1)

        # --- links (coluna esquerda, topo)
        frm_links = self._card(col_esq, "Links")
        frm_links.grid(row=0, column=0, sticky="ew")

        self.txt_urls = tk.Text(
            frm_links,
            height=4,
            wrap="word",
            font=(FONTE_MONO, 10),
            relief="flat",
            bd=1,
            padx=10,
            pady=8,
            highlightthickness=1,
        )
        self.txt_urls.pack(side="left", fill="both", expand=True)

        col_botoes = ttk.Frame(frm_links)
        col_botoes.pack(side="left", fill="y", padx=(10, 0))
        ttk.Button(
            col_botoes, text="Colar", style="Accent.TButton",
            command=self._colar, width=12,
        ).pack(fill="x", pady=(0, 6))
        ttk.Button(
            col_botoes, text="Limpar", command=self._limpar_urls, width=12
        ).pack(fill="x")
        self.lbl_dica_links = ttk.Label(
            frm_links,
            text="Cole um link por linha. Playlists também funcionam.",
            font=(FONTE, 9),
            foreground="#6b7280",
        )
        self.lbl_dica_links.place(relx=0.01, rely=1.0, anchor="sw", y=-2)

        # --- busca integrada (coluna esquerda, baixo)
        frm_busca = self._card(col_esq, "Buscar no YouTube")
        frm_busca.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        frm_busca.columnconfigure(0, weight=1)
        frm_busca.rowconfigure(2, weight=1)

        self.var_busca = tk.StringVar()
        ttk.Entry(frm_busca, textvariable=self.var_busca).grid(
            row=0, column=0, sticky="ew"
        )

        linha_busca = ttk.Frame(frm_busca)
        linha_busca.grid(row=1, column=0, sticky="ew", pady=(8, 6))
        self.btn_buscar = ttk.Button(
            linha_busca, text="Buscar", style="Accent.TButton",
            command=self._buscar, width=12,
        )
        self.btn_buscar.pack(side="left")
        self.lbl_dica_busca = ttk.Label(
            linha_busca,
            text="Duplo clique no resultado adiciona o link",
            font=(FONTE, 9),
            foreground="#6b7280",
        )
        self.lbl_dica_busca.pack(side="left", padx=8)

        frm_tabela_busca = ttk.Frame(frm_busca)
        frm_tabela_busca.grid(row=2, column=0, sticky="nsew")
        frm_tabela_busca.columnconfigure(0, weight=1)
        frm_tabela_busca.rowconfigure(0, weight=1)

        colunas_busca = ("titulo", "duracao", "url")
        self.tree_busca = ttk.Treeview(
            frm_tabela_busca,
            columns=colunas_busca,
            show="headings",
            displaycolumns=("titulo", "duracao"),
            height=4,
        )
        self.tree_busca.heading("titulo", text="Título")
        self.tree_busca.heading("duracao", text="Duração")
        self.tree_busca.column("titulo", width=520, anchor="w")
        self.tree_busca.column("duracao", width=80, anchor="center")
        self.tree_busca.column("url", width=0)
        scroll_busca = ttk.Scrollbar(
            frm_tabela_busca, orient="vertical", command=self.tree_busca.yview
        )
        self.tree_busca.configure(yscrollcommand=scroll_busca.set)
        self.tree_busca.grid(row=0, column=0, sticky="nsew")
        scroll_busca.grid(row=0, column=1, sticky="ns")
        self.tree_busca.bind("<Double-1>", self._adicionar_selecionado)

        # --- configuracoes (coluna direita, topo)
        frm_cfg = self._card(col_dir, "Configurações")
        frm_cfg.grid(row=0, column=0, sticky="ew")
        frm_cfg.columnconfigure(1, weight=1)

        ttk.Label(frm_cfg, text="Pasta de saída:", font=(FONTE, 10, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        self.var_pasta = tk.StringVar()
        ttk.Entry(frm_cfg, textvariable=self.var_pasta).grid(
            row=0, column=1, sticky="ew", padx=8
        )
        ttk.Button(frm_cfg, text="Procurar...", command=self._escolher_pasta).grid(
            row=0, column=2
        )
        ttk.Button(frm_cfg, text="Abrir", command=self._abrir_pasta).grid(
            row=0, column=3, padx=(4, 0)
        )

        ttk.Label(
            frm_cfg, text="Formato:", font=(FONTE, 10, "bold")
        ).grid(row=1, column=0, sticky="w", pady=(12, 0))
        self.cmb_formato = ttk.Combobox(
            frm_cfg, values=FORMATOS, state="readonly", width=10
        )
        self.cmb_formato.grid(row=1, column=1, sticky="w", padx=8, pady=(12, 0))
        self.cmb_formato.current(0)

        ttk.Label(
            frm_cfg, text="Qualidade:", font=(FONTE, 10, "bold")
        ).grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.cmb_qualidade = ttk.Combobox(
            frm_cfg,
            values=[q[0] for q in QUALIDADES],
            state="readonly",
            width=24,
        )
        self.cmb_qualidade.grid(
            row=2, column=1, columnspan=3, sticky="ew", pady=(8, 0)
        )
        self.cmb_qualidade.current(0)

        self.var_tags = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            frm_cfg,
            text="Salvar tags ID3 e capa do vídeo",
            variable=self.var_tags,
        ).grid(row=3, column=0, columnspan=4, sticky="w", pady=(12, 0))

        # --- acoes (coluna direita, baixo)
        frm_acoes = self._card(col_dir, "Ações")
        frm_acoes.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        frm_acoes.columnconfigure(0, weight=1)
        frm_acoes.columnconfigure(1, weight=1)

        self.btn_baixar = tk.Button(
            frm_acoes,
            text="⬇  Baixar áudio",
            command=self._iniciar,
            bg="#4f46e5",
            fg="white",
            activebackground="#4338ca",
            activeforeground="white",
            relief="flat",
            font=(FONTE, 11, "bold"),
            padx=18,
            pady=10,
            cursor="hand2",
            highlightthickness=0,
        )
        self.btn_baixar.grid(row=0, column=0, columnspan=2, sticky="ew")

        self.btn_cancelar = ttk.Button(
            frm_acoes,
            text="Cancelar",
            command=self._cancelar,
            state="disabled",
        )
        self.btn_cancelar.grid(row=0, column=2, sticky="ew", padx=(8, 0))

        self.barra = ttk.Progressbar(
            frm_acoes, mode="determinate", maximum=100
        )
        self.barra.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(14, 0))

        self.var_status = tk.StringVar(value="Pronto")
        self.lbl_status = tk.Label(
            frm_acoes, textvariable=self.var_status, bg=FUNDO, font=(FONTE, 9, "bold")
        )
        self.lbl_status.grid(row=2, column=0, columnspan=3, sticky="w", pady=(10, 0))

        # --- painel inferior: fila e registro lado a lado
        painel = ttk.PanedWindow(frm_principal, orient="horizontal")
        painel.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=(14, 0))

        frm_fila = self._card(painel, "Fila de downloads")
        frm_log = self._card(painel, "Registro")
        painel.add(frm_fila, weight=3)
        painel.add(frm_log, weight=2)

        colunas = ("num", "titulo", "status", "progresso")
        self.tree = ttk.Treeview(frm_fila, columns=colunas, show="headings", height=8)
        for col, texto, largura in (
            ("num", "#", 42),
            ("titulo", "Titulo / link", 420),
            ("status", "Status", 140),
            ("progresso", "Progresso", 90),
        ):
            self.tree.heading(col, text=texto)
            self.tree.column(col, width=largura, anchor="center" if col != "titulo" else "w")

        scroll = ttk.Scrollbar(frm_fila, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.tree.tag_configure("ok", foreground="#15803d")
        self.tree.tag_configure("erro", foreground="#dc2626")
        self.tree.tag_configure("ativo", foreground="#1d4ed8")

        self.log = ScrolledText(
            frm_log,
            height=8,
            wrap="word",
            font=(FONTE_MONO, 9),
            state="disabled",
            bg="#ffffff",
            highlightthickness=0,
            padx=8,
            pady=6,
        )
        self.log.pack(fill="both", expand=True)
        self.log.tag_configure("erro", foreground="#b91c1c")
        self.log.tag_configure("ok", foreground="#15803d")
        self.log.tag_configure("aviso", foreground="#b45309")

        # --- rodape
        self.rodape = tk.Frame(self, bg=FUNDO, height=24)
        self.rodape.pack(fill="x", side="bottom")
        self.lbl_rodape = tk.Label(
            self.rodape,
            text="Código aberto  •  yt-dlp (Unlicense) + FFmpeg (LGPL/GPL)  •  use apenas conteúdos que você tem direito de baixar",
            bg=FUNDO,
            fg="#9ca3af",
            font=(FONTE, 8),
        )
        self.lbl_rodape.pack(side="left", padx=14)

    # --------------------------------------------------------------- utilitarios

    def _log(self, mensagem: str, tipo: str = "info") -> None:
        hora = datetime.now().strftime("%H:%M:%S")
        self.log.config(state="normal")
        self.log.insert("end", f"[{hora}] {mensagem}\n", tipo)
        self.log.config(state="disabled")
        self.log.see("end")

    def _colar(self) -> None:
        try:
            texto = self.clipboard_get()
        except tk.TclError:
            messagebox.showinfo("Area de transferencia", "Nao ha texto copiado.")
            return
        self.txt_urls.delete("1.0", "end")
        self.txt_urls.insert("1.0", texto.strip())

    def _limpar_urls(self) -> None:
        self.txt_urls.delete("1.0", "end")

    def _escolher_pasta(self) -> None:
        atual = self.var_pasta.get().strip() or str(Path.home() / "Music")
        escolhida = filedialog.askdirectory(initialdir=atual, title="Pasta de saida")
        if escolhida:
            self.var_pasta.set(escolhida)

    def _abrir_pasta(self) -> None:
        pasta = Path(self.var_pasta.get().strip() or str(Path.home() / "Music"))
        pasta.mkdir(parents=True, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(pasta)  # noqa: S606
            elif sys.platform == "darwin":
                subprocess.run(["open", str(pasta)], check=False)
            else:
                subprocess.run(["xdg-open", str(pasta)], check=False)
        except OSError as exc:
            messagebox.showerror("Erro", f"Nao foi possivel abrir a pasta:\n{exc}")

    def _checar_ambiente(self) -> None:
        self._log(f"yt-dlp {yt_dlp.version.__version__} carregado.")
        encontrado, caminho = verificar_ffmpeg()
        if encontrado:
            self._log(f"FFmpeg encontrado: {caminho}")
        else:
            if sys.platform == "win32":
                instrucao = "Instale com:  winget install Gyan.FFmpeg"
            elif sys.platform == "darwin":
                instrucao = "Instale com:  brew install ffmpeg"
            else:
                instrucao = (
                    "Instale com o gerenciador de pacotes da sua distribuicao "
                    "(ex.: sudo apt install ffmpeg)"
                )
            texto = (
                "O FFmpeg nao foi encontrado no PATH.\n\n"
                f"{instrucao}\n"
                "Depois reinicie o OpenTube MP3."
            )
            self._log("[AVISO] FFmpeg nao encontrado.", "aviso")
            messagebox.showwarning("FFmpeg necessario", texto)
        if not any(shutil.which(n) for n in ("node", "deno", "bun")):
            self._log(
                "Dica: instale Node.js ou Deno para maxima compatibilidade com o YouTube.",
                "aviso",
            )

    # ------------------------------------------------------------------ busca

    @staticmethod
    def _formatar_duracao(segundos: float | None) -> str:
        if not segundos:
            return "--:--"
        total = int(segundos)
        horas, restante = divmod(total, 3600)
        minutos, segundos = divmod(restante, 60)
        if horas:
            return f"{horas}:{minutos:02d}:{segundos:02d}"
        return f"{minutos:02d}:{segundos:02d}"

    def _buscar(self) -> None:
        termo = self.var_busca.get().strip()
        if not termo:
            messagebox.showwarning("Busca", "Digite algo para pesquisar.")
            return
        self.btn_buscar.config(state="disabled")
        self._log(f"Buscando no YouTube: {termo}")
        threading.Thread(
            target=self._buscar_thread, args=(termo,), daemon=True
        ).start()

    def _buscar_thread(self, termo: str) -> None:
        try:
            resultados = buscar_youtube(termo)
            self.eventos.put(("busca_resultados", resultados))
        except Exception as exc:  # noqa: BLE001 - falha na busca nao fecha o app
            self.eventos.put(("busca_erro", str(exc)[:300]))
        finally:
            self.eventos.put(("busca_fim",))

    def _adicionar_selecionado(self, _evento: object = None) -> None:
        selecionados = self.tree_busca.selection()
        if not selecionados:
            return
        urls = [self.tree_busca.item(i, "values")[2] for i in selecionados]

        atual = self.txt_urls.get("1.0", "end").strip()
        linhas = [linha.strip() for linha in atual.splitlines() if linha.strip()]
        for url in urls:
            if url not in linhas:
                linhas.append(url)
        self.txt_urls.delete("1.0", "end")
        self.txt_urls.insert("1.0", "\n".join(linhas))
        self._log(f"{len(urls)} link(s) adicionado(s) à caixa de links.")

    def _set_ocupado(self, ocupado: bool) -> None:
        self.btn_baixar.config(state="disabled" if ocupado else "normal")
        self.btn_cancelar.config(state="normal" if ocupado else "disabled")

    # ------------------------------------------------------------------ acoes

    def _iniciar(self) -> None:
        if self.gerenciador.ocupado:
            return

        texto = self.txt_urls.get("1.0", "end").strip()
        urls = [linha.strip() for linha in texto.splitlines() if linha.strip()]
        if not urls:
            messagebox.showwarning("Sem links", "Cole pelo menos um link na caixa de texto.")
            return

        suspeitos = [u for u in urls if "://" not in u and "www." not in u]
        if suspeitos and not messagebox.askyesno(
            "Conferir links",
            "Alguns links parecem incompletos:\n"
            + "\n".join(suspeitos[:3])
            + "\n\nMesmo assim tentar?",
        ):
            return

        pasta = self.var_pasta.get().strip() or str(Path.home() / "Music")
        try:
            Path(pasta).expanduser().mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            messagebox.showerror("Pasta invalida", str(exc))
            return

        indice = self.cmb_qualidade.current()
        qualidade = QUALIDADES[indice][1] if 0 <= indice < len(QUALIDADES) else "0"
        opcoes = OpcoesDownload(
            pasta_saida=str(Path(pasta).expanduser()),
            formato=self.cmb_formato.get().lower(),
            qualidade=qualidade,
            incluir_tags=self.var_tags.get(),
        )

        self.tree.delete(*self.tree.get_children())
        self.barra["value"] = 0
        self.gerenciador.iniciar(urls, opcoes)

    def _cancelar(self) -> None:
        if self.gerenciador.ocupado:
            self.gerenciador.cancelar()
            self.btn_cancelar.config(state="disabled")
            self.var_status.set("Cancelando...")

    def _ao_fechar(self) -> None:
        if self.gerenciador.ocupado and not messagebox.askyesno(
            "Sair", "Ha downloads em andamento. Cancelar e fechar?"
        ):
            return
        self.gerenciador.cancelar()
        self._salvar_config()
        self.destroy()

    # ------------------------------------------------------------ eventos/thread

    def _processar_eventos(self) -> None:
        """Esvazia a fila na thread da interface (Tkinter exige isso)."""
        try:
            while True:
                try:
                    self._tratar_evento(self.eventos.get_nowait())
                except queue.Empty:
                    break
                except Exception as exc:  # noqa: BLE001 - um evento ruim nao mata a fila
                    print(f"Erro ao processar evento: {exc!r}", file=sys.stderr)
        finally:
            try:
                self.after(100, self._processar_eventos)
            except tk.TclError:
                pass  # janela ja fechada

    def _tratar_evento(self, evento: tuple) -> None:
        tipo = evento[0]
        if tipo == "inicio":
            self._log(f"Iniciando {evento[1]} download(s).")
            self._set_ocupado(True)
            self.var_status.set("Iniciando...")
        elif tipo == "item":
            self._atualizar_item(evento[1], evento[2])
        elif tipo == "erro":
            self._log(f"[ERRO] {evento[2]}", "erro")
        elif tipo == "log":
            self._log(str(evento[1]))
        elif tipo == "busca_resultados":
            self.tree_busca.delete(*self.tree_busca.get_children())
            for pos, resultado in enumerate(evento[1]):
                self.tree_busca.insert(
                    "",
                    "end",
                    values=(
                        resultado["titulo"],
                        self._formatar_duracao(resultado.get("duracao")),
                        resultado["url"],
                    ),
                    tags=("faixa",) if pos % 2 else (),
                )
            self._log(f"{len(evento[1])} resultado(s) encontrado(s).", "ok")
        elif tipo == "busca_erro":
            self._log(f"[ERRO] {evento[1]}", "erro")
        elif tipo == "busca_fim":
            self.btn_buscar.config(state="normal")
        elif tipo == "fim":
            concluidos, total = evento[1], evento[2]
            self._set_ocupado(False)
            self.barra["value"] = 100 if total else 0
            self.var_status.set(f"Concluido: {concluidos}/{total}")
            self._log(f"Fim da fila: {concluidos} de {total} arquivo(s).", "ok")

    def _atualizar_item(self, indice: int, item: ItemDownload) -> None:
        iid = str(indice)
        if not self.tree.exists(iid):
            self._reconstruir_lista()
            return

        if item.status == "Concluido":
            tag = "ok"
        elif item.status in ("Erro", "Cancelado"):
            tag = "erro"
        elif item.status == "Na fila":
            tag = ""
        else:
            tag = "ativo"

        etiquetas = []
        if indice % 2:
            etiquetas.append("faixa")
        if tag:
            etiquetas.append(tag)
        self.tree.item(
            iid,
            values=(
                indice + 1,
                item.titulo or item.url,
                item.status,
                f"{item.progresso:.0f}%",
            ),
            tags=tuple(etiquetas),
        )
        self._atualizar_progresso(item)

    def _reconstruir_lista(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for indice, item in enumerate(self.gerenciador.itens):
            self.tree.insert(
                "",
                "end",
                iid=str(indice),
                values=(
                    indice + 1,
                    item.titulo or item.url,
                    item.status,
                    f"{item.progresso:.0f}%",
                ),
                tags=("faixa",) if indice % 2 else (),
            )

    def _atualizar_progresso(self, item: ItemDownload | None = None) -> None:
        itens = self.gerenciador.itens
        if itens:
            media = sum(i.progresso for i in itens) / len(itens)
        else:
            media = 0.0
        self.barra["value"] = media

        ativos = [
            i
            for i in itens
            if i.status in ("Baixando", "Convertendo...", "Baixando playlist")
        ]
        if ativos:
            self.var_status.set(f"Processando {len(ativos)} item(ns) - {media:.0f}%")
        elif item and item.detalhes:
            self.var_status.set(item.detalhes[:70])


def main() -> None:
    App().mainloop()


if __name__ == "__main__":
    main()
