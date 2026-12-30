"""Conversa pessoal no terminal SSH. Cada gravação exige um pedido explícito."""

import sqlite3
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

from . import library, status
from .assistant import Assistant, message
from .chat import Chat
from .game_details import GROUP, info
from .game_dialogue import GameDialogue
from .language import normalize
from .learning import Feedback
from .reader import Reader, command
from .recommend import FUN, Recommendations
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
        self.picks = Recommendations(bot.clock)
        self.browse = GameDialogue(bot.clock)

    def request(self, text, voice=False):
        if result := self.browse.request(text):
            self.bot.reset()
            self.picks.reset()
            return result
        if len(text) <= 240 and text.isprintable() and FUN.fullmatch(normalize(text)):
            self.bot.reset()
            self.picks.reset()
            if "jogos" not in self.bot.topics.skipped and (games := library.scan()):
                self.picks.accepts("sugere um jogo")
                return self.picks.suggest(games)
            return {
                "status": "info",
                "local": True,
                "message": "Que tal inventares uma história em três frases? Começa com «Hoje o meu frigorífico pediu férias.»",
            }
        if reply := self.picks.follow_up(text):
            return reply
        if len(text) <= 240 and text.isprintable() and GROUP.fullmatch(normalize(text)):
            return info(
                "De que jogo estás a falar? Diz «procura o jogo» seguido do nome."
            )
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
                self.browse.load(args.get("players"))
                return self.browse.page()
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


def main(spoken=False, free=False):
    print(
        "CAMÕES · Chat local experimental · sem ações"
        if free
        else "CAMÕES · Conversa pessoal · ações em simulação"
    )
    print(
        "Escreve um pedido ou «comandos». /voz usa o microfone do Acer, /sair termina."
    )
    if spoken:
        print("Enter grava uma frase no Acer. As respostas são lidas na sala.")
    print("/tv abre o controlo real. /chat conversa livre. /comandos volta ao guia.")
    model = Chat()
    chat = Conversation(Assistant(Feedback()))
    while True:
        try:
            text = input("Chat local › " if free else "Tu › ").strip()
            if text == "/tv":
                raise SystemExit(42)
            if text in {"/chat", "/comandos", "/limpar"}:
                model = Chat()
                chat = Conversation(Assistant(Feedback()))
                if text != "/limpar":
                    free = text == "/chat"
                print(
                    "Conversa livre sem ações." if free else "Guia e consultas locais."
                )
                continue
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
            if free:
                print("A pensar no Acer…", flush=True)
                reply = {"status": "info", "message": model.ask(text)}
            else:
                reply = chat.request(text, voice)
            show("Camões › " + message(reply))
            for i, option in enumerate(reply.get("choices", []), 1):
                prefix = f"{i}." if reply.get("page") else "·"
                show(f"  {prefix} {option}")
            if (
                not free
                and reply.get("steps")
                and reply["steps"][0]["action"] == "app.launch"
            ):
                print("Para abrir na televisão, escreve /tv e escolhe a aplicação.")
            if spoken:
                speak(reply)
        except (KeyboardInterrupt, EOFError):
            return
        except subprocess.SubprocessError:
            print(
                "Falha na geração local. Verifica llama-cpp e a memória disponível."
                if free
                else "Falha na captação ou transcrição."
            )
        except (OSError, sqlite3.Error, ValueError) as exc:
            chat = Conversation(Assistant(Feedback()))
            show(
                str(exc)
                if isinstance(exc, ValueError)
                else "Consulta ou captação indisponível. Verifica a instalação."
            )
