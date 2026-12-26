"""Ensaio sintético em Linux com eSpeak NG e ffmpeg."""

import resource
import subprocess
import sys
import time
from statistics import median

from camoes.assistant import Assistant
from camoes.voice import FRAME, RATE, speech, transcribe

times = []
for phrase in (
    "Camões, dá-me a lista de comandos",
    "Lista de comandos",
    "Ajuda",
    "Baixa o volume",
    "Abre o Spotify",
):
    wav = subprocess.check_output(
        ["espeak-ng", "-v", "pt", "-s", "145", "--stdout", phrase]
    )
    pcm = subprocess.check_output(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-i",
            "-",
            "-ar",
            str(RATE),
            "-ac",
            "1",
            "-f",
            "s16le",
            "-",
        ],
        input=wav,
    )
    audio = speech(pcm[i : i + FRAME] for i in range(0, len(pcm), FRAME))
    start = time.perf_counter()
    try:
        text = transcribe(
            audio,
            sys.argv[1],
            context="--context" in sys.argv,
            fast="--fast" in sys.argv,
        )
    except ValueError:
        text = ""
    times.append(time.perf_counter() - start)
    reply = Assistant().request(text, voice=True)
    print(
        phrase,
        "→",
        text,
        "→",
        reply.get("message", reply["status"]),
        round(times[-1], 2),
        flush=True,
    )
print(
    "Mediana em segundos",
    round(median(times), 2),
    "Pico de processo filho em MiB",
    round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024, 1),
)
