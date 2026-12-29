"""Conversa pessoal no terminal SSH. Cada gravação exige um pedido explícito."""

import sqlite3
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

from . import library, status
from .assistant import Assistant, message
from .learning import Feedback
from .reader import Reader, command
from .recommend import Recommendations
from .voice import listen


def microphone(device):
    model = Path.home() / ".local/share/camoes/models/ggml-base-q5_1.bin"
    print("Fala agora no Acer. Até sete segundos.", flush=True)
    return listen(
        SimpleNamespace(
            model=model,
            audio=None,
            device=device,
            threshold=250,
            context=True,
            fast=True,
        )
    )


class Conversation:
    def __init__(self, bot):
        self.bot = bot
        self.picks = Recommendations()
        self.games = None
        self.start = 0
        self.players = None

    def request(self, text, voice=False):
        if self.games is not None and text.casefold() in ("mais jogos", "anteriores"):
            new = self.start + (3 if text.casefold() == "mais jogos" else -3)
            if 0 <= new < len(library.select(self.games, self.players)):
                self.start = new
                return library.page(self.games, self.players, new)
        self.games = None
        if not self.bot.pending and self.picks.accepts(text):
            self.bot.reset()
            return self.picks.suggest(library.scan())
        reply = self.bot.request(text, voice=voice)
        steps = reply.get("steps", [])
        if reply["status"] == "simulated" and len(steps) == 1:
            action, args = steps[0]["action"], steps[0]["args"]
            if action in status.READINGS and not args:
                return {
                    "status": "info",
                    "message": status.describe(action),
                    "local": True,
                }
            if action == "games.list":
                self.games = library.scan()
                self.players = args.get("players")
                self.start = 0
                return library.page(self.games, self.players)
        return reply


def show(text):
    print("".join(c if c.isprintable() else " " for c in text))


def speak(reply):
    text = message(reply)
    if "«" in text or "→" in text:
        text = "Consulta o telemóvel para confirmar."
    elif reply.get("page"):
        text += " " + " ".join(
            f"{i}. {item}." for i, item in enumerate(reply["choices"], 1)
        )
    try:
        try:
            command("calma")
            engine = "calma"
        except FileNotFoundError:
            engine = "espeak"
        reader = Reader(text, engine)
        try:
            deadline = time.monotonic() + 40
            while reader.poll() is None and time.monotonic() < deadline:
                time.sleep(0.1)
            if reader.poll() != 0:
                print("Leitura interrompida. Consulta a resposta no telemóvel.")
        finally:
            reader.stop()
    except OSError:
        print("Leitura indisponível. Verifica a instalação da voz.")


def main(spoken=False):
    print("CAMÕES · Conversa pessoal · ações em simulação")
    print(
        "Escreve um pedido ou «comandos». /voz usa o microfone do Acer, /sair termina."
    )
    if spoken:
        print("Enter grava uma frase no Acer. As respostas são lidas na sala.")
    chat = Conversation(Assistant(Feedback()))
    while True:
        try:
            text = input("Tu › ").strip()
            if text == "/sair":
                return
            if not text and spoken:
                text = "/voz"
            if not text:
                continue
            voice = text in {"/voz", "/alsa"}
            if voice:
                text = microphone("acer" if text == "/voz" else "default")
                show("Ouvi › " + text)
            reply = chat.request(text, voice)
            show("Camões › " + message(reply))
            for i, option in enumerate(reply.get("choices", []), 1):
                prefix = f"{i}." if reply.get("page") else "·"
                show(f"  {prefix} {option}")
            if spoken:
                speak(reply)
        except (KeyboardInterrupt, EOFError):
            return
        except (OSError, sqlite3.Error, subprocess.SubprocessError, ValueError) as exc:
            chat = Conversation(Assistant(Feedback()))
            show(
                str(exc)
                if isinstance(exc, ValueError)
                else "Consulta ou captação indisponível. Verifica a instalação."
            )
