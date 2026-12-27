"""Leitura local opcional com cancelamento da síntese e da reprodução."""

import shutil
import subprocess
from pathlib import Path

PROFILES = {"normal": ("1.0", "0.5"), "calma": ("1.12", "0.4")}
RATE = 22050


def directory():
    return Path.home() / ".local/share/camoes/piper"


def command(profile):
    length, noise = PROFILES[profile]
    root = directory()
    binary = root / "venv/bin/piper"
    model = root / "pt.onnx"
    if not all(path.is_file() for path in (binary, model, root / "pt.onnx.json")):
        raise FileNotFoundError("Instala primeiro a voz com scripts/piper_pt.py.")
    return [
        str(binary),
        "-m",
        str(model),
        "--length-scale",
        length,
        "--noise-scale",
        noise,
        "--output-raw",
    ]


def player():
    if shutil.which("paplay"):
        return ["paplay", "--raw", "--format=s16le", f"--rate={RATE}", "--channels=1"]
    return ["aplay", "-q", "-t", "raw", "-f", "S16_LE", "-r", str(RATE), "-c", "1"]


class Reader:
    def __init__(self, text, engine="espeak"):
        self.processes = []
        piper = engine in PROFILES
        argv = command(engine) if piper else ["espeak-ng", "-v", "pt", "--stdin"]
        synth = subprocess.Popen(
            argv,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE if piper else subprocess.DEVNULL,
        )
        self.processes.append(synth)
        try:
            with synth.stdin:
                if piper:
                    with synth.stdout:
                        self.processes.append(
                            subprocess.Popen(player(), stdin=synth.stdout)
                        )
                synth.stdin.write(text[:800].encode("utf-8"))
        except OSError:
            self.stop()
            raise

    def poll(self):
        codes = [proc.poll() for proc in self.processes]
        if None in codes:
            return None
        return next((code for code in codes if code), 0)

    def stop(self):
        for proc in reversed(self.processes):
            if proc.poll() is None:
                proc.kill()
            proc.wait()
