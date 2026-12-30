"""Entrada opcional por ALSA e whisper.cpp. Áudio apenas em memória."""

import argparse
import os
import select
import shutil
import subprocess
import time
import wave
from array import array
from pathlib import Path

from .acer_audio import SOURCE, route
from .assistant import Assistant, message

RATE = 16000
FRAME = 3200


class NoSpeech(ValueError):
    """Janela sem voz suficiente."""


def speech(frames, threshold=250):
    audio = bytearray()
    heard = quiet = 0
    for frame in frames:
        samples = array("h", frame)
        audio.extend(frame)
        if sum(x * x for x in samples) > len(samples) * threshold**2:
            heard += 1
            quiet = 0
        elif heard:
            quiet += 1
            if quiet >= 10:
                if heard >= 2:
                    break
                heard = 0
    if heard < 2:
        raise NoSpeech("Não ouvi voz. Verifica o microfone e tenta novamente.")
    return bytes(audio)


def record(device, threshold, stop=None, *, full=False):
    direct = device == "acer" and shutil.which("parec")
    device, env = route(device)
    with subprocess.Popen(
        [
            "parec",
            "--raw",
            "--format=s16le",
            "--rate=16000",
            "--channels=1",
            "--latency-msec=100",
            f"--device={SOURCE}",
        ]
        if direct
        else [
            "arecord",
            "-q",
            "-D",
            device,
            "-r",
            "16000",
            "-c",
            "1",
            "-f",
            "S16_LE",
            "-t",
            "raw",
            "-d",
            "7",
        ],
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ) as proc:

        def frames():
            end = time.monotonic() + (7 if direct else 9)
            remaining = 7 * RATE * 2
            buf = b""
            while remaining and time.monotonic() < end:
                if stop is not None and stop.is_set():
                    return
                wait = min(1.5, max(0, end - time.monotonic()))
                if not select.select([proc.stdout], [], [], wait)[0]:
                    if time.monotonic() >= end:
                        return
                    raise ValueError("Microfone sem resposta.")
                part = os.read(proc.stdout.fileno(), FRAME - len(buf))
                if not part:
                    if proc.wait(timeout=1):
                        if direct:
                            raise ValueError(
                                "Falha na entrada do Acer. Verifica o PipeWire na sessão do quiosque."
                            )
                        raise ValueError(
                            "Microfone indisponível. Para a rota Acer verifica se alsa-plugins está instalado."
                        )
                    return
                remaining -= len(part)
                buf += part
                if len(buf) == FRAME:
                    yield buf
                    buf = b""

        try:
            return b"".join(frames()) if full else speech(frames(), threshold)
        finally:
            if proc.poll() is None:
                proc.kill()


def read_wav(path, threshold):
    with wave.open(str(path), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (
            1,
            2,
            RATE,
        ) or wav.getnframes() > RATE * 15:
            raise ValueError("Usa WAV PCM mono de 16 bits a 16 kHz até 15 segundos.")
        return speech(iter(lambda: wav.readframes(FRAME // 2), b""), threshold)


def transcribe(audio, model, *, context=False, fast=False):
    if not hasattr(os, "memfd_create"):
        raise ValueError("A transcrição requer Linux com memfd.")
    with os.fdopen(os.memfd_create("camoes"), "w+b") as stream:
        return decode(audio, model, stream, context, fast)


def decode(audio, model, stream, context, fast):
    hints = (
        [
            "--prompt",
            "Português europeu. Lista de comandos, ajuda, volume, Spotify, YouTube, jogos, rádio, Kodi."
            if context == "call"
            else "Português europeu. Camões, lista de comandos, ajuda, volume, Spotify, YouTube, jogos, rádio, Kodi.",
        ]
        if context
        else []
    )
    with wave.open(stream, "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", ""))
        wav.writeframes(audio)
    stream.seek(0)
    result = subprocess.run(
        [
            "whisper-cli",
            "-m",
            str(model),
            "-l",
            "pt",
            "-t",
            "2",
            "-nt",
            "-np",
            *(["-bs", "1", "-bo", "1", "-nf"] if fast else []),
            *hints,
            "-f",
            "/dev/stdin",
        ],
        stdin=stream,
        capture_output=True,
        timeout=45,
        check=True,
    )
    text = " ".join(result.stdout.decode().split())
    if not text:
        raise ValueError("Não percebi a gravação. Tenta outra vez.")
    return text


def listen(args):
    if (
        not args.model
        or not Path(args.model).is_file()
        or not shutil.which("whisper-cli")
    ):
        raise ValueError("Verifica whisper-cli e --model. Usa --diagnose.")
    audio = (
        read_wav(args.audio, args.threshold)
        if args.audio
        else record(args.device, args.threshold)
    )
    return transcribe(audio, args.model, context=args.context, fast=args.fast)


def run(argv):
    parser = argparse.ArgumentParser(
        description="CAMÕES · Simulação local. Usa também camoes --chat ou camoes 'pedido'."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--tv", action="store_true", help="painel da sala")
    mode.add_argument("--audio", metavar="WAV")
    mode.add_argument("--diagnose", action="store_true")
    parser.add_argument("--model", default=os.getenv("CAMOES_MODEL"))
    parser.add_argument("--device", default="default")
    parser.add_argument("--threshold", type=int, default=250)
    parser.add_argument("--speak", action="store_true")
    parser.add_argument(
        "--reader",
        choices=("espeak", "normal", "calma"),
        help="ativa leitura por eSpeak ou Piper PT-PT",
    )

    parser.add_argument(
        "--wake", metavar="PASTA_VOSK", help="escutar Ó Camões no painel"
    )
    parser.add_argument(
        "--context", action="store_true", help="fornecer vocabulário de sala ao Whisper"
    )
    parser.add_argument(
        "--shared",
        action="store_true",
        help="painel de sala sem microfone nem memória pessoal",
    )
    parser.add_argument(
        "--fast", action="store_true", help="descodificação rápida experimental"
    )
    parser.add_argument("--windowed", action="store_true")
    args = parser.parse_args(argv)
    if args.reader:
        if not args.tv:
            parser.error("--reader requer o painel da sala")
        args.speak = True
    else:
        args.reader = "espeak"
    if args.shared and (not args.tv or args.wake):
        parser.error("--shared requer --tv sem --wake")
    if args.wake and not args.tv:
        parser.error("--wake requer --tv")
    if args.wake and (
        not args.model
        or not Path(args.model).is_file()
        or not shutil.which("whisper-cli")
    ):
        parser.error("Para a escuta instala whisper-cli e indica --model.")
    if not 1 <= args.threshold <= 32767:
        parser.error("Limiar entre 1 e 32767.")
    if args.diagnose:
        for name in ("arecord", "whisper-cli", "espeak-ng"):
            print(name, shutil.which(name) or "em falta")
        print(
            "Modelo",
            args.model if args.model and Path(args.model).is_file() else "em falta",
        )
        print("Entrada", args.device)
        if shutil.which("arecord"):
            subprocess.run(["arecord", "-L"], check=False, timeout=5)
        return
    if args.tv:
        try:
            import tkinter as tk

            from .tv import Panel
        except ImportError:
            parser.error("Instala Tk para Python.")
        try:
            root = tk.Tk()
        except tk.TclError:
            parser.error("Abre o painel na sessão gráfica do Acer.")
        panel = Panel(root, args)
        try:
            root.mainloop()
        finally:
            panel.close()
        return
    try:
        phrase = listen(args)
        reply = Assistant().request(phrase, voice=True)
        print("Ouvi", phrase)
        print(message(reply), *reply.get("choices", []), sep="\n")
    except (
        OSError,
        ValueError,
        subprocess.SubprocessError,
        wave.Error,
        EOFError,
    ) as exc:
        parser.error(f"Falha de áudio. {exc}")
