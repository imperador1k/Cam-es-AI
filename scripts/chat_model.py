"""Transfere exclusivamente a versão verificada do modelo de conversa."""

import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from camoes.chat import MODEL, URL, verify


def install():
    root = Path.home() / ".local/share/camoes/models"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = root / MODEL
    if target.exists():
        verify(target)
    else:
        print("A descarregar o Qwen3 0.6B Q8 · 639 MB", flush=True)
        with tempfile.TemporaryDirectory(dir=root) as folder:
            temp = Path(folder) / MODEL
            with (
                urllib.request.urlopen(URL, timeout=90) as response,
                temp.open("wb") as out,
            ):
                shutil.copyfileobj(response, out)
            verify(temp)
            temp.chmod(0o600)
            temp.replace(target)
    print("Modelo de conversa verificado.")
    if not (shutil.which("llama-completion") or shutil.which("llama-cli")):
        print("Falta o pacote llama-cpp no Arch Linux.")


if __name__ == "__main__":
    try:
        install()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Instalação interrompida · {exc}") from None
