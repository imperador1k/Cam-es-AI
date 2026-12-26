"""Painel local navegável com as teclas que o ADEGA Remote já envia."""

import queue
import sqlite3
import subprocess
import threading
import tkinter as tk

from .assistant import Assistant, message
from .guide import PAGES
from .learning import Feedback
from .voice import listen

BG = "#0b1626"
TILE = "#182b41"
TEXT = "#f2f7ff"
MINT = "#64e3c2"
GOLD = "#ffcf72"
DIM = "#a7bed3"


class Panel:
    def __init__(self, root, args):
        self.root = root
        self.args = args
        self.store = Feedback()
        self.bot = Assistant(self.store)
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
        self.label("SIMULAÇÃO LOCAL", 0.57, 0.03, 0.38, 0.06, GOLD, 0.72, "e")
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
            "Esquerda e direita   Categorias      Cima e baixo   Escolher      OK   Enviar      Voltar   Cancelar      Tab   Falar",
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

    def font(self, size):
        return ("Helvetica", -int(self.unit * size), "bold")

    def label(self, text, x, y, w, h, color, size, anchor="w"):
        widget = tk.Label(
            self.root, text=text, font=self.font(size), bg=BG, fg=color, anchor=anchor
        )
        widget.place(relx=x, rely=y, relwidth=w, relheight=h)
        return widget

    def display(self, reply):
        self.reply = reply
        page = reply.get("page")
        self.title.configure(
            text=f"{page}    ·    {list(PAGES).index(page) + 1} / {len(PAGES)}"
            if page
            else "CAMÕES"
        )
        answer = message(reply)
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
        self.actions = ["Falar", "Comandos", "Corrigir", "Sair"] + reply.get(
            "choices", []
        )
        for i, action in enumerate(self.actions):
            side = i < 4
            caption = action if side else f"{i - 3}    {action}" if page else action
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
                rely=0.34 + 0.095 * (i if side else i - 4),
                relwidth=0.245 if side else 0.635,
                relheight=0.081,
            )
            self.buttons.append(b)
        self.select(4 if page else 0)
        if self.args.speak:
            spoken = message(reply)
            if page:
                spoken += " " + " ".join(
                    f"{n}. {x}." for n, x in enumerate(reply["choices"], 1)
                )
            elif "«" in spoken or "→" in spoken:
                spoken = "Consulta o ecrã para confirmar."
            self.stop_reader()
            try:
                self.reader = subprocess.Popen(
                    ["espeak-ng", "-v", "pt", "--stdin"], stdin=subprocess.PIPE
                )
                self.reader.stdin.write(spoken.encode())
                self.reader.stdin.close()
            except OSError:
                self.title.configure(text="Voz indisponível · verifica espeak-ng")

    def stop_reader(self):
        if self.reader and self.reader.poll() is None:
            self.reader.kill()
            self.reader.wait()

    def close(self):
        self.stop_reader()
        self.store.close()

    def select(self, index):
        self.index = index % len(self.buttons)
        for i, b in enumerate(self.buttons):
            b.configure(
                bg=GOLD if i == self.index else TILE,
                activebackground=GOLD if i == self.index else MINT,
                fg=BG if i == self.index else (MINT if i < 4 else TEXT),
            )

    def key(self, event):
        k = event.keysym
        if self.busy:
            if k == "Escape":
                self.discard = True
                self.answer.configure(text="A descartar gravação…")
            return "break"
        if k in ("Up", "Down"):
            self.select(self.index + (1 if k == "Down" else -1))
        elif k in ("Left", "Right") and not self.entry.get():
            pages = list(PAGES)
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
        if i == 0:
            self.busy = True
            self.discard = False
            self.stop_reader()
            self.answer.configure(
                text="Fala agora. Até 7 segundos, depois aguarda a transcrição."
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
            self.display(self.bot.request(text, voice=voice))
        except (OSError, sqlite3.Error):
            self.bot.reset()
            self.display(
                {
                    "status": "info",
                    "message": "Falha na memória local. Verifica as permissões.",
                }
            )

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
        else:
            self.send(text, voice=True)
