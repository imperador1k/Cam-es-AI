"""Verifica a edição Cinematic e ensaia uma frase local sem executar ações."""

import argparse
import hashlib
import shutil
import subprocess
import sys
import time
from pathlib import Path

REFERENCE = {
    "launcher.py": "f60312147cd0a2630804dd81cfb11a15da81031a98a5815c363638706c67d045",
    "adega_ui/catalog.py": "93ed12d8a594fae5cc9f0b2e4ddff855258930ec071aa742826f03b10bba1c13",
    "adega_ui/screen.py": "6052c51e3edd7db6809843d03e6b03f92e92e6c5b10592d0d89315cee98cccec",
}


def compare(root):
    root = root.resolve()
    matches = True
    for name, expected in REFERENCE.items():
        try:
            ok = hashlib.sha256((root / name).read_bytes()).hexdigest() == expected
        except OSError:
            ok = False
        print(name, "coincide" if ok else "diferente ou inacessível")
        matches &= ok
    return matches


def trial():
    from camoes.assistant import Assistant
    from camoes.guide import help_page
    from camoes.language import normalize
    from camoes.voice import record, transcribe

    model = Path.home() / ".local/share/camoes/models/ggml-base-q5_1.bin"
    if not model.is_file():
        raise ValueError("Modelo Whisper Base Q5_1 em falta.")
    for tool in ("arecord", "whisper-cli"):
        if not shutil.which(tool):
            raise ValueError(f"Falta {tool}.")
    print("Fala agora · Lista de comandos", flush=True)
    audio = record("default", 250)
    start = time.monotonic()
    text = transcribe(audio, model, fast=True, context=True)
    print("Transcrição em %.1f s" % (time.monotonic() - start), repr(text))
    reply = Assistant().request(text, voice=True)
    print("Resultado em simulação", reply["status"])
    if reply["status"] == "help":
        if help_page(normalize(text)):
            print("Pedido de ajuda reconhecido.")
        else:
            print("Pedido não identificado. Guia automático.")
        print("A mostrar três exemplos na TV durante dez segundos.", flush=True)
        subprocess.run(
            [Path.home() / ".local/bin/camoes-sala", "--overlay"],
            check=True,
            timeout=16,
        )
    else:
        print("O pedido de ajuda não foi reconhecido. Nenhuma ação executada.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--voice-test", action="store_true", help="ouvir uma frase até sete segundos"
    )
    args = parser.parse_args()
    if not compare(Path("/opt/adega-update/runtime/current/tv")):
        print("Não aplicar o patch. O teste de voz é independente do lançador.")
    if args.voice_test:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
        try:
            trial()
        except (ImportError, OSError, ValueError, subprocess.SubprocessError) as exc:
            parser.error(str(exc))
