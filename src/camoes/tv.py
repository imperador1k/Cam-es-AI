"""Painel local navegável com as teclas que o ADEGA Remote já envia."""

import queue
import sqlite3
import subprocess
import threading
import time
import tkinter as tk

from . import library, status
from .adega import BUTTONS, controls_for
from .assistant import Assistant, message
from .guide import PAGES
from .learning import Feedback
from .reader import Reader
from .recommend import Recommendations
from .room_test import RoomTest
from .voice import listen
from .wake import Detector, wait_for_call

BG = "#0b1626"
TILE = "#182b41"
TEXT = "#f2f7ff"
MINT = "#64e3c2"
GOLD = "#ffcf72"
DIM = "#a7bed3"


class Panel:
    def __init__(self, root, args, *, remote=None):
        self.shared = getattr(args, "shared", False)
        if self.shared and (remote or getattr(args, "wake", None)):
            raise ValueError(
                "O painel partilhado não permite escuta nem controlos diretos."
            )
        self.pages = [name for name in PAGES if not self.shared or name != "Pessoal"]
        self.test = None
        self.expiry = None
        self.remote = remote
        self.wake = bool(getattr(args, "wake", None))
        self.detector = None
        self.stop = threading.Event()
        self.watching = False
        self.manual = False
        self.inbox = queue.Queue()
        self.root = root
        self.args = args
        self.store = None if self.shared else Feedback()
        self.bot = Assistant(self.store)
        self.picks = Recommendations()
        self.results = queue.Queue()
        self.busy = False
        self.reader = None
        root.title("CAMÕES · Sala")
        root.configure(bg=BG)
        w, h = root.winfo_screenwidth(), root.winfo_screenheight()
        if args.windowed:
            w, h = min(w, 1100), min(h, 660)
        else:
            root.attributes("-fullscreen", True)
        root.geometry(f"{w}x{h}")
        self.unit = max(11, int(min(w / 57, h / 32)))
        self.label("CAMÕES   /   SALA", 0.05, 0.03, 0.45, 0.06, MINT, 1.15)
        self.status = self.label(
            "SIMULAÇÃO LOCAL",
            0.50,
            0.03,
            0.35 if self.shared else 0.45,
            0.06,
            GOLD,
            0.72,
            "e",
        )
        self.title = self.label("", 0.05, 0.10, 0.9, 0.085, TEXT, 1.65)
        self.answer = self.label("", 0.05, 0.19, 0.9, 0.13, DIM, 1)
        self.answer.configure(wraplength=int(0.89 * w), justify="left")
        self.entry = tk.Entry(
            root,
            bg=TILE,
            fg=TEXT,
            insertbackground=MINT,
            relief="flat",
            font=self.font(0.95),
        )
        self.entry.place(relx=0.05, rely=0.835, relwidth=0.9, relheight=0.063)
        self.label(
            "Esquerda e direita   Categorias      Cima e baixo   Escolher      OK   Enviar      Voltar   Cancelar      Tab   Falar"
            if not self.shared
            else "Setas   Navegar       OK   Enviar       Voltar   Cancelar       Modo partilhado",
            0.05,
            0.91,
            0.9,
            0.07,
            DIM,
            0.76,
        )
        self.buttons = []
        root.bind("<KeyPress>", self.key)
        root.bind_all("<Tab>", self.key)
        self.entry.bind("<Tab>", self.key)
        self.entry.focus_set()
        self.display(self.bot.guide("Início"))
        if self.wake or self.args.speak:
            self.tick()

    def watch(self):
        try:
            if self.detector is None:
                self.detector = Detector(self.args.wake)
            self.inbox.put(wait_for_call(self.detector, self.args, self.stop))
        except Exception:  # noqa: BLE001
            self.inbox.put(None)

    def tick(self):
        if self.reader and (code := self.reader.poll()) is not None:
            self.reader = None
            if code:
                self.title.configure(
                    text="Falha na leitura · verifica o leitor e o áudio"
                )
        if not self.inbox.empty():
            result = self.inbox.get()
            self.watching = False
            if result is None:
                self.wake = False
                self.manual = False
                self.display(
                    {
                        "status": "info",
                        "message": "Escuta desligada. Verifica Vosk, o modelo e o microfone.",
                    }
                )
            elif (
                result and not self.stop.is_set() and self.wake and not self.entry.get()
            ):
                self.manual = True
        if not self.watching and not self.busy:
            if self.manual:
                self.manual = False
                self.choose(0)
            elif (
                self.wake
                and not self.entry.get()
                and not self.reply.get("controls")
                and not self.reply.get("waiting")
                and self.test is None
                and (not self.reader or self.reader.poll() is not None)
            ):
                self.stop.clear()
                self.watching = True
                threading.Thread(target=self.watch, daemon=True).start()
        state = (
            "PEDIDO POR VOZ"
            if self.busy
            else "A OUVIR · Ó CAMÕES"
            if self.watching and not self.stop.is_set()
            else "ESCUTA EM PAUSA"
            if self.wake
            else "ESCUTA DESLIGADA"
        )
        self.status.configure(
            text="ADEGA · CONTROLO MANUAL"
            if self.reply.get("controls")
            else ("CONSULTA LOCAL" if self.reply.get("local") else "SIMULAÇÃO")
            + "  /  "
            + state
        )
        self.root.after(150, self.tick)

    def font(self, size):
        return ("Helvetica", -int(self.unit * size), "bold")

    def label(self, text, x, y, w, h, color, size, anchor="w"):
        widget = tk.Label(
            self.root, text=text, font=self.font(size), bg=BG, fg=color, anchor=anchor
        )
        widget.place(relx=x, rely=y, relwidth=w, relheight=h)
        return widget

    def expire_controls(self):
        self.expiry = None
        if not self.busy and self.reply.get("controls"):
            self.display(
                {
                    "status": "info",
                    "message": "Tempo esgotado. Volta a abrir os controlos.",
                }
            )

    def display(self, reply):
        if self.expiry is not None:
            self.root.after_cancel(self.expiry)
            self.expiry = None
        self.stop.set()
        self.manual = False
        if self.shared and reply.get("page") == "Pessoal":
            reply = self.bot.guide("Início")
        if not reply.get("testing"):
            self.test = None
        if self.remote and (options := controls_for(reply)):
            reply = {
                **reply,
                "choices": options,
                "controls": True,
                "message": message(reply) + " Escolhe um botão para enviar ao ADEGA.",
            }
        if reply.get("controls"):
            self.control_until = time.monotonic() + 15
            self.expiry = self.root.after(15000, self.expire_controls)
        self.reply = reply
        self.status.configure(
            text="ADEGA · CONTROLO MANUAL"
            if reply.get("controls")
            else "CONSULTA LOCAL"
            if reply.get("local")
            else "SIMULAÇÃO LOCAL"
        )
        page = reply.get("page")
        self.title.configure(
            text=f"{page}    ·    {self.pages.index(page) + 1} / {len(self.pages)}"
            if page
            else "CAMÕES"
        )
        answer = message(reply)
        if self.shared and answer == "Escolhe uma opção ou diz o número.":
            answer = "Usa as setas para escolher e confirma com OK."
        self.answer.configure(text=answer, font=self.font(1))
        if (
            self.answer.winfo_reqheight() > self.root.winfo_height() * 0.13
            and len(answer) > 140
        ):
            self.answer.configure(font=self.font(0.76))
            if self.answer.winfo_reqheight() > self.root.winfo_height() * 0.13:
                self.bot.reset()
                return self.display(
                    {
                        "status": "info",
                        "message": "Texto demasiado longo para confirmar. Usa o modo --chat.",
                    }
                )
        for button in self.buttons:
            button.destroy()
        self.buttons = []
        side_actions = ["Falar", "Comandos", "Corrigir", "Sair"]
        if not self.shared:
            side_actions.append("Testar voz")
        if self.shared:
            side_actions = ["Início", "Comandos", "Som", "Sair"]
        if getattr(self.args, "wake", None):
            side_actions.append("Pausar escuta" if self.wake else "Ativar escuta")
        if self.remote:
            side_actions.append("ADEGA")
        self.offset = len(side_actions)
        self.actions = side_actions + reply.get("choices", [])
        for i, action in enumerate(self.actions):
            side = i < self.offset
            caption = (
                action
                if side
                else f"{i - self.offset + 1}    {action}"
                if page
                else action
            )
            if reply.get("controls"):
                caption = {
                    "Volume − 3": "Baixar 3 pontos",
                    "Volume + 3": "Subir 3 pontos",
                }.get(action, caption)
            b = tk.Button(
                self.root,
                text=caption,
                font=self.font(0.92 if side else 1),
                anchor="w",
                padx=self.unit,
                relief="flat",
                bd=0,
                highlightthickness=0,
                activebackground=MINT,
                activeforeground=BG,
                takefocus=False,
                command=lambda n=i: self.choose(n),
            )
            b.place(
                relx=0.05 if side else 0.315,
                rely=0.34
                + (0.475 / self.offset * i if side else 0.095 * (i - self.offset)),
                relwidth=0.245 if side else 0.635,
                relheight=min(0.081, 0.415 / self.offset) if side else 0.081,
            )
            self.buttons.append(b)
        self.select(self.offset if page else 0)
        if reply.get("waiting"):
            self.stop_reader()
        elif self.args.speak:
            spoken = message(reply)
            if page:
                spoken += " " + " ".join(
                    f"{n}. {x}." for n, x in enumerate(reply["choices"], 1)
                )
            elif not self.test and ("«" in spoken or "→" in spoken):
                spoken = "Consulta o ecrã para confirmar."
            self.stop_reader()
            try:
                self.reader = Reader(spoken, getattr(self.args, "reader", "espeak"))
            except OSError:
                self.title.configure(
                    text="Voz indisponível · verifica o leitor e o áudio"
                )

    def stop_reader(self):
        if self.reader:
            self.reader.stop()
            self.reader = None

    def close(self):
        self.stop.set()
        self.stop_reader()
        if self.store:
            self.store.close()

    def select(self, index):
        self.index = index % len(self.buttons)
        for i, b in enumerate(self.buttons):
            b.configure(
                bg=GOLD if i == self.index else TILE,
                activebackground=GOLD if i == self.index else MINT,
                fg=BG if i == self.index else (MINT if i < self.offset else TEXT),
            )

    def key(self, event):
        k = event.keysym
        if self.watching:
            self.stop.set()
        if self.busy:
            if k == "Escape":
                self.discard = True
                self.answer.configure(text="A descartar gravação…")
            return "break"
        if k in ("Up", "Down"):
            self.select(self.index + (1 if k == "Down" else -1))
        elif k in ("Left", "Right") and not self.entry.get():
            pages = self.pages
            index = (pages.index(self.bot.page) + (1 if k == "Right" else -1)) % len(
                pages
            )
            self.display(self.bot.guide(pages[index]))
        elif k in ("Return", "KP_Enter"):
            if self.entry.get().strip():
                self.send(self.entry.get().strip())
            else:
                self.choose(self.index)
        elif k == "Escape":
            self.entry.delete(0, "end")
            self.bot.request("cancelar")
            self.picks.reset()
            self.display(self.bot.guide("Início"))
        elif k == "Tab":
            self.choose(0)
        else:
            return
        return "break"

    def choose(self, i):
        if self.busy:
            return
        self.entry.focus_set()
        if self.shared and i in (0, 2):
            self.display(self.bot.guide("Som" if i == 2 else "Início"))
            return
        action = self.actions[i]
        if self.reply.get("library") and action in ("Mais jogos", "Anteriores"):
            self.game_index += 3 if action == "Mais jogos" else -3
            self.display(library.page(self.games, self.players, self.game_index))
            return
        if action == "Testar voz":
            self.entry.delete(0, "end")
            self.bot.request("cancelar")
            self.test = RoomTest()
            self.display(self.test.prompt())
            return
        if i == 0 and self.watching:
            self.stop.set()
            self.manual = True
            return
        if action in ("Pausar escuta", "Ativar escuta"):
            self.wake = not self.wake
            self.manual = False
            self.display(self.bot.guide("Início"))
            return
        if self.remote and (
            action == "ADEGA" or self.reply.get("controls") and i >= self.offset
        ):
            self.bot.request("cancelar")
            if action == "ADEGA":
                info = "Estes botões enviam ações ao ADEGA."
            elif time.monotonic() >= self.control_until:
                self.display(
                    {
                        "status": "info",
                        "message": "Tempo esgotado. Volta a abrir os controlos.",
                    }
                )
                return
            else:
                info = self.remote.press(action)
            self.display(
                {
                    "status": "info",
                    "message": info,
                    "controls": True,
                    "choices": list(BUTTONS),
                }
            )
            return
        if i == 0:
            self.started = time.monotonic()
            self.busy = True
            self.discard = False
            self.stop_reader()
            self.answer.configure(
                text=f"Fala agora · «{self.test.phrase}»"
                if self.test
                else "Fala agora. Até 7 segundos, depois aguarda a transcrição."
            )
            threading.Thread(target=self.capture, daemon=True).start()
            self.root.after(100, self.poll)
        elif i == 3:
            self.root.destroy()
        else:
            self.send(self.actions[i])

    def send(self, text, voice=False):
        self.entry.delete(0, "end")
        try:
            if not self.shared and not self.bot.pending and self.picks.accepts(text):
                self.bot.reset()
                self.lookup("A escolher um jogo…", library.scan, self.picks.suggest)
                return
            reply = self.bot.request(text, voice=voice)
            steps = reply.get("steps", [])
            if not self.shared and reply["status"] == "simulated" and len(steps) == 1:
                action = steps[0]["action"]
                if action == "games.list":
                    self.list_games(steps[0]["args"].get("players"))
                    return
                if action in status.READINGS and not steps[0]["args"]:
                    self.read_status(action)
                    return
            self.display(reply)
        except (OSError, sqlite3.Error):
            self.bot.reset()
            self.display(
                {
                    "status": "info",
                    "message": "Falha na memória local. Verifica as permissões.",
                }
            )

    def read_status(self, action):
        self.lookup(
            "A consultar o Acer…",
            lambda: status.describe(action),
            lambda text: {"status": "info", "message": text, "local": True},
        )

    def list_games(self, players):
        def first_page(games):
            self.games = games
            self.players = players
            self.game_index = 0
            return library.page(games, players)

        self.lookup("A consultar a biblioteca local…", library.scan, first_page)

    def lookup(self, message, read, render):
        waiting = {"status": "info", "message": message, "local": True, "waiting": True}
        self.display(waiting)
        results = queue.Queue()

        def scan():
            try:
                results.put(read())
            except (OSError, ValueError, sqlite3.Error):
                results.put(None)

        def finish():
            if self.reply is not waiting or self.busy:
                return
            if results.empty():
                self.root.after(100, finish)
                return
            value = results.get()
            if value is None:
                self.display(
                    {
                        "status": "info",
                        "message": "Consulta indisponível.",
                        "local": True,
                    }
                )
            else:
                self.display(render(value))

        threading.Thread(target=scan, daemon=True).start()
        self.root.after(100, finish)

    def capture(self):
        try:
            self.results.put((listen(self.args), None))
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            self.results.put((None, str(exc)))

    def poll(self):
        if self.results.empty():
            self.root.after(100, self.poll)
            return
        self.busy = False
        text, error = self.results.get()
        if self.discard:
            self.send("cancelar")
        elif error:
            reply = self.bot.guide("Início")
            reply["message"] = error
            self.display(reply)
        elif self.test:
            self.display(self.test.score(text, time.monotonic() - self.started))
        else:
            self.send(text, voice=True)
