"""Instala e testa a voz portuguesa Tugão sem alterar o Python do sistema."""

import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import venv
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from camoes.reader import PROFILES, RATE, command, directory, player

BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_PT/tug%C3%A3o/medium/pt_PT-tug%C3%A3o-medium."
FILES = {
    "onnx": "f90d87efaa88ba0d24018f7e74a0ea3feeddeb407bf46332322a3824e9451219",
    "onnx.json": "511b014b3baeeb7dabc0c96b35ebdc1a039e9436f6912ec94cd85e6a7a6a533e",
}
TEXT = "Olá, Imperador. Sou o Camões. Queres ouvir música ou preferes escolher um jogo para esta noite?"


def verify(path, expected):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"Ficheiro inesperado · {path.name}")


def install(root):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    env = root / "venv"
    venv.create(env, with_pip=True)
    subprocess.run(
        [
            str(env / "bin/python"),
            "-I",
            "-m",
            "pip",
            "install",
            "--only-binary=:all:",
            "piper-tts==1.9.2",
        ],
        check=True,
    )
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        for suffix, expected in FILES.items():
            dest = root / ("pt." + suffix)
            if dest.exists():
                verify(dest, expected)
                continue
            path = Path(tmp) / dest.name
            with (
                urllib.request.urlopen(BASE + suffix, timeout=90) as response,
                path.open("wb") as file,
            ):
                shutil.copyfileobj(response, file)
            verify(path, expected)
            path.replace(dest)


def sample(profile, play=False):
    for suffix, digest in FILES.items():
        verify(directory() / ("pt." + suffix), digest)
    pcm = subprocess.run(
        command(profile),
        input=TEXT.encode(),
        stdout=subprocess.PIPE,
        timeout=60,
        check=True,
    ).stdout
    if len(pcm) % 2 or len(pcm) < RATE * 2 or not any(pcm):
        raise ValueError("A voz não produziu áudio válido.")
    print(f"Piper PT-PT · {profile} · {len(pcm) / (RATE * 2):.1f} s de áudio")
    if play:
        subprocess.run(player(), input=pcm, timeout=45, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--install", action="store_true", help="instalar numa pasta pessoal"
    )
    parser.add_argument("--play", action="store_true", help="tocar nas colunas")
    parser.add_argument("--profile", choices=PROFILES, default="normal")
    args = parser.parse_args()
    try:
        if args.install:
            install(directory())
        sample(args.profile, args.play)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
