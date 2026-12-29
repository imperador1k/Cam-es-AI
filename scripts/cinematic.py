"""Verifica a edição Cinematic e ensaia uma frase local sem executar ações."""

import argparse
import hashlib
import os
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


CATALOG = "adega_ui/catalog.py"
CARD = {
    CATALOG: "711eea75b1f83daa28dbef352f7707d944d7c67330bc15432a823242f1fc17d0",
    "adega_ui/assets/art/camoes.svg": "2965017e6d14ed74d5ac142519acc68f3299c17098638e82997367cc494b806b",
}


def compare(root):
    root = root.resolve()
    hashes = {}
    for name in REFERENCE.keys() | CARD.keys():
        try:
            hashes[name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
        except OSError:
            hashes[name] = None
    integrated = hashes[CATALOG] == CARD[CATALOG]
    expected = REFERENCE | CARD if integrated else REFERENCE
    matches = True
    for name, digest in expected.items():
        ok = hashes[name] == digest
        print(name, "coincide" if ok else "diferente ou inacessível")
        matches &= ok
    if not matches:
        print("ADEGA · versão por confirmar")
    elif integrated:
        print("ADEGA · cartão CAMÕES integrado em Ouvir")
        panel = Path.home() / ".local/bin/camoes-sala"
        if not panel.is_file() or not os.access(panel, os.X_OK):
            print("Painel indisponível nesta conta.")
    else:
        print("ADEGA · compatível, ainda sem cartão")
    return matches


def trial(*, sample=False, device="default", threshold=250):
    from camoes.assistant import Assistant
    from camoes.guide import help_page
    from camoes.language import normalize
    from camoes.mic_test import capture, source_status
    from camoes.voice import read_wav, transcribe

    model = Path.home() / ".local/share/camoes/models/ggml-base-q5_1.bin"
    if not model.is_file():
        raise ValueError("Modelo Whisper Base Q5_1 em falta.")
    print(source_status())
    if not shutil.which("whisper-cli"):
        raise ValueError("Falta whisper-cli. Verifica o pacote whisper-cpp.")
    if sample:
        from scripts.install import verify

        print("Autoteste · sem microfone, colunas ou janela na TV.", flush=True)
        verify(model)
        print("Modelo Base Q5_1 verificado.")
        audio = read_wav(
            Path(__file__).resolve().parents[1] / "tests/fixtures/lista.wav", 250
        )
    else:
        if not (device == "acer" and shutil.which("parec")) and not shutil.which(
            "arecord"
        ):
            raise ValueError("Falta arecord.")
        audio = capture(device, threshold)
    print("A transcrever localmente com o Whisper…", flush=True)
    start = time.monotonic()
    try:
        text = transcribe(audio, model, fast=True, context=True)
    except subprocess.CalledProcessError as exc:
        raise ValueError(
            f"Whisper terminou com código {exc.returncode}. Verifica whisper-cli e o modelo."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise ValueError("O Whisper excedeu 45 segundos.") from exc
    print(
        "Transcrição em %.1f s" % (time.monotonic() - start),
        repr(text) if sample else "concluída",
    )
    reply = Assistant().request(text, voice=True)
    print("Resultado em simulação", reply["status"])
    if sample:
        if reply["status"] != "help" or not help_page(normalize(text)):
            raise ValueError("O exemplo não foi reconhecido como ajuda explícita.")
        print("Autoteste concluído · pedido de ajuda reconhecido.")
        return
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--self-test",
        action="store_true",
        help="verificar o Whisper com voz sintética sem abrir o microfone",
    )
    parser.add_argument(
        "--device",
        choices=("acer", "default", "pulse", "pipewire", "plughw:PCH,0"),
        default="default",
    )
    parser.add_argument("--threshold", type=int, default=250)
    mode.add_argument(
        "--voice-test", action="store_true", help="ouvir uma frase até sete segundos"
    )
    args = parser.parse_args()
    if not compare(Path("/opt/adega-update/runtime/current/tv")):
        print("Não aplicar o patch. O teste de voz é independente do lançador.")
    if not 1 <= args.threshold <= 32767:
        parser.error("Limiar entre 1 e 32767.")
    if args.voice_test or args.self_test:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
        if args.self_test:
            from camoes.status import report

            report()
        try:
            trial(sample=args.self_test, device=args.device, threshold=args.threshold)
        except (ImportError, OSError, ValueError, subprocess.SubprocessError) as exc:
            parser.error(str(exc))
