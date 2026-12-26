"""Verificação sintética da chamada isolada e de frases de controlo."""

import resource
import subprocess
import sys
import time
from statistics import median

from camoes.voice import FRAME, RATE, speech
from camoes.wake import Detector

detector = Detector(sys.argv[1])
times = []
for phrase in (
    "Ó Camões",
    "Camões",
    "Ó Camões, ajuda",
    "Camões, dá-me a lista de comandos",
    "Lista de comandos",
    "Ajuda",
    "Baixa o volume",
    "Abre o Spotify",
    "A televisão está ligada",
    "Não abras o Spotify",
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
    pcm += bytes(10 * FRAME)
    audio = speech(pcm[i : i + FRAME] for i in range(0, len(pcm), FRAME))
    t = time.monotonic()
    matched = detector.matches(audio)
    times.append(time.monotonic() - t)
    print(phrase, matched, flush=True)
print(
    "Mediana de deteção (s)",
    round(median(times), 3),
    "Pico do processo (MiB)",
    round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
)
