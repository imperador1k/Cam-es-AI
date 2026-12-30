"""Escuta opcional de uma frase dirigida ao Camões, na sessão SSH."""

import re
import select
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .language import normalize
from .mic_test import measure
from .voice import NoSpeech, record, transcribe

PREFIX = re.compile(
    r"(?:(?:ó|o|ei|olá|ola)[, ]+)?cam[õo]es(?:[,!:.? ]+)(.+)", re.IGNORECASE
)
STOP = {
    "para de ouvir",
    "pra de ouvir",
    "deixa de ouvir",
    "desliga o microfone",
    "termina a escuta",
}


def stop_requested(text):
    # A missing or misheard name must not prevent a request to stop.
    key = normalize(text)
    return key in STOP or any(key.endswith(" " + phrase) for phrase in STOP)


class Deadline:
    def __init__(self):
        self.end = time.monotonic() + 30
        self.pipe = None
        if hasattr(select, "poll"):
            try:
                monitor = select.poll()
                monitor.register(sys.stdin, select.POLLHUP | select.POLLERR)
                self.pipe = monitor
            except (OSError, ValueError, TypeError):
                pass

    def is_set(self):
        return time.monotonic() >= self.end or bool(self.pipe and self.pipe.poll(0))


def addressed(text):
    if not text.isprintable() or len(text) > 400:
        return None
    match = PREFIX.fullmatch(text.strip())
    if not match:
        return None
    command = match[1].strip()
    if not command or command.startswith("/") or not any(c.isalnum() for c in command):
        return None
    return command


def recognition_model():
    model = Path.home() / ".local/share/camoes/models/ggml-base-q5_1.bin"
    if not model.is_file() or not shutil.which("whisper-cli"):
        raise ValueError("Verifica whisper-cli e instala o modelo com ~/camoes modelo.")
    return model


def check_voice():
    """Ensaio isolado. Nunca encaminha o texto para o assistente."""
    report = []
    try:
        pcm = record("acer", 250, full=True)
        measure(pcm, emit=report.append)
        model = recognition_model()
        start = time.monotonic()
        text = transcribe(pcm, model, context="call", fast=True)
        report.append(f"Whisper · {time.monotonic() - start:.1f} s")
        command = addressed(text)
        if not command:
            report.append(
                "Não reconheci «Camões» seguido de um pedido. Repete a frase ou usa /voz sem o nome."
            )
        elif normalize(command) in {"lista de comandos", "listas de comandos"}:
            report.append(
                "Reconheci «Camões, lista de comandos». Podes experimentar /escuta."
            )
        else:
            report.append(
                "Reconheci o nome, mas o pedido não corresponde a «lista de comandos»."
            )
    except ValueError as exc:
        report.append(str(exc))
    except (OSError, subprocess.SubprocessError):
        report.append("Falha na transcrição." if report else "Falha na captação.")
    return {"message": " ".join(report)}


def listen_once(bot):
    model = recognition_model()
    deadline = Deadline()
    heard = False
    while not deadline.is_set():
        try:
            pcm = record("acer", 250, deadline)
        except NoSpeech:
            continue
        if deadline.is_set():
            break
        heard = True
        text = transcribe(pcm, model, context="call", fast=True)
        if stop_requested(text):
            return {"message": "Escuta terminada."}
        if deadline.is_set():
            break
        command = addressed(text)
        if not command:
            continue
        if stop_requested(command):
            return {"message": "Escuta terminada."}
        reply = bot.request(command, voice=True)
        reply["heard"] = text
        reply["listen_again"] = "suggestion" not in reply
        return reply
    return {
        "message": "Não reconheci «Camões» seguido de um pedido. Experimenta /testevoz e diz «Camões, lista de comandos»."
        if heard
        else "Sem voz suficiente. Usa /testevoz e diz «Camões, lista de comandos».",
        "listen_again": True,
    }
