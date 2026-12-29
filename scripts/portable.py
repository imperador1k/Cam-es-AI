"""Instalação local do motor CPU Linux x86-64 sem alterar o sistema."""

import hashlib
import platform
import shutil
import signal
import subprocess
import tempfile
import urllib.request
import zipfile
from pathlib import Path

RELEASE = "b6500"
URL = f"https://github.com/ggml-org/llama.cpp/releases/download/{RELEASE}/llama-{RELEASE}-bin-ubuntu-x64.zip"
DIGEST = "716803084e565fe779bc2d01ea576c418be141f8fabac97509bc6d7c3cd786b2"
FILES = (
    "llama-cli",
    "libllama.so",
    "libggml.so",
    "libggml-base.so",
    "libggml-cpu-x64.so",
    "libggml-cpu-sse42.so",
    "libggml-cpu-sandybridge.so",
    "libggml-cpu-haswell.so",
)


def test(binary):
    # O sudo -H muda HOME, mas o ggml também inspeciona a pasta corrente.
    try:
        proc = subprocess.run(
            [binary, "--version"],
            cwd="/",
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=10,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ValueError("O motor não respondeu a --version em 10 segundos.") from exc
    if proc.returncode:
        code = proc.returncode
        reason = signal.Signals(-code).name if code < 0 else f"código {code}"
        lines = (proc.stderr or proc.stdout).decode(errors="replace").splitlines()
        detail = " | ".join(
            "".join(c for c in line if c.isprintable())[:220]
            for line in (lines if len(lines) <= 5 else lines[:2] + lines[-3:])
        )
        raise ValueError(
            f"{Path(binary).name} --version · {reason} · {detail or 'sem diagnóstico'}"
        )


def unpack(archive, dest):
    if (
        archive.stat().st_size > 32 * 1024 * 1024
        or hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST
    ):
        raise ValueError("Motor não verificado. Instalação cancelada.")
    with zipfile.ZipFile(archive) as source:
        for name in FILES:
            path = dest / name
            path.write_bytes(source.read("build/bin/" + name))
            path.chmod(0o700 if name == "llama-cli" else 0o600)
    test(dest / "llama-cli")


def ensure():
    system = shutil.which("llama-completion") or shutil.which("llama-cli")
    if system:
        test(system)
        print("Motor do sistema disponível.")
        return
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise ValueError("O motor portátil requer Linux x86-64.")
    root = Path.home() / ".local/share/camoes"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = root / f"llama-{RELEASE}"
    if target.exists():
        test(target / "llama-cli")
        return
    print("A instalar o motor local verificado do llama.cpp · 13 MB", flush=True)
    with tempfile.TemporaryDirectory(dir=root) as folder:
        archive = Path(folder) / "runtime.zip"
        with (
            urllib.request.urlopen(URL, timeout=90) as response,
            archive.open("wb") as stream,
        ):
            shutil.copyfileobj(response, stream)
        dest = Path(folder) / "bin"
        dest.mkdir(mode=0o700)
        unpack(archive, dest)
        dest.rename(target)
    print("Motor local instalado.")
