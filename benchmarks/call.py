"""Comparação local de chamadas sintéticas. Nenhum pedido é executado."""

import subprocess
import sys
import time

from camoes.call import addressed, stop_requested
from camoes.reader import command
from camoes.voice import transcribe

PHRASES = (
    "Camões, lista de comandos.",
    "Camões, quantos jogos temos?",
    "Ó Camões, abre o YouTube.",
    "Camões, baixa o volume.",
    "Abre o YouTube.",
    "Não abras o YouTube.",
    "Estava a falar sobre Camões.",
    "Camões, para de ouvir.",
)


def synthesize(text):
    pcm = subprocess.run(
        command("calma"), input=text.encode(), capture_output=True, check=True
    ).stdout
    return subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-f",
            "s16le",
            "-ar",
            "22050",
            "-i",
            "-",
            "-ar",
            "16000",
            "-f",
            "s16le",
            "-",
        ],
        input=pcm,
        capture_output=True,
        check=True,
    ).stdout


if __name__ == "__main__":
    for phrase in PHRASES:
        audio = synthesize(phrase)
        for context in (False, True, "call"):
            start = time.monotonic()
            text = transcribe(audio, sys.argv[1], context=context, fast=True)
            result = "parar" if stop_requested(text) else addressed(text)
            print(
                phrase,
                context,
                text,
                result,
                round(time.monotonic() - start, 2),
                flush=True,
            )
