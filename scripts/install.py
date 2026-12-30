"""Instalação local e reversível do painel. Não altera serviços nem a tampa."""

import argparse
import hashlib
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = "ggml-base-q5_1.bin"
DIGEST = "422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898"
HEADER = b"#!/usr/bin/env python3\n# CAMOES-SALA-v1\n"
MAIN = """import sys, os
from pathlib import Path
from camoes.voice import run

args=sys.argv[1:]
if args == ["--observe"]:
    from camoes.observe import main
    main()
    sys.exit(0)
if args == ["--worker"]:
    from camoes.hybrid import worker
    worker()
    sys.exit(0)
if args in (["--conversa"], ["--falar"], ["--chat"]):
    from camoes.conversation import main
    main(spoken=args == ["--falar"], free=args == ["--chat"])
    sys.exit(0)
if args == ["--status"]:
    from camoes.status import report
    report()
    sys.exit(0)
if args == ["--games"]:
    from camoes.library import report
    report()
    sys.exit(0)
if args[:1] == ["--guide"]:
    from camoes.guide_service import main
    main(args[1:])
if args in (["--overlay"], ["--overlay-service"]):
    from camoes.overlay import run as overlay
    overlay(persistent=args == ["--overlay-service"])
    sys.exit(0)
model=Path.home()/".local/share/camoes/models/ggml-base-q5_1.bin"
if model.is_file() and not os.getenv("CAMOES_MODEL") and "--model" not in args:
    args+=["--model",str(model),"--context","--fast"]
run(args if "--diagnose" in args else ["--tv",*args])
"""


def verify(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != DIGEST:
        raise ValueError("Modelo inesperado. Verifica o ficheiro antes de continuar.")


def model_install(directory, source):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = directory / MODEL
    if target.exists():
        verify(target)
        return
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        path = Path(tmp) / MODEL
        if source:
            shutil.copyfile(source, path)
        else:
            url = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/" + MODEL
            with (
                urllib.request.urlopen(url, timeout=60) as response,
                path.open("wb") as out,
            ):
                shutil.copyfileobj(response, out)
        verify(path)
        path.chmod(0o600)
        path.replace(target)


def install(home, *, voice=False, source=None, remove=False):
    target = home / ".local/bin/camoes-sala"
    if target.is_symlink() or target.exists() and not target.is_file():
        raise ValueError("Destino ocupado.")
    if target.exists():
        with target.open("rb") as f:
            if f.read(len(HEADER)) != HEADER:
                raise ValueError("Já existe outro programa no destino.")
    if remove:
        target.unlink(missing_ok=True)
        return
    if voice or source:
        model_install(home / ".local/share/camoes/models", source)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        path = Path(tmp) / target.name
        path.write_bytes(HEADER)
        with zipfile.ZipFile(path, "a", compression=zipfile.ZIP_DEFLATED) as app:
            app.writestr("__main__.py", MAIN)
            for module in sorted((ROOT / "src/camoes").glob("*.py")):
                app.write(module, "camoes/" + module.name)
        path.chmod(0o700)
        path.replace(target)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--voice", action="store_true", help="transferir modelo Base Q5_1"
    )
    mode.add_argument(
        "--model-only", action="store_true", help="instalar só o modelo Base Q5_1"
    )
    mode.add_argument("--source", type=Path, help="instalar modelo local verificado")
    mode.add_argument("--remove", action="store_true", help="remover apenas o programa")
    args = parser.parse_args()
    if vars(args).pop("model_only"):
        try:
            model_install(Path.home() / ".local/share/camoes/models", None)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        print("Modelo Whisper Base Q5_1 verificado.")
        return
    if not args.remove:
        if sys.version_info < (3, 10):  # noqa: UP036
            parser.error("Requer Python 3.10 ou superior.")
        try:
            import tkinter

            print("Tk", tkinter.TkVersion)
        except ImportError:
            parser.error("Instala o pacote tk.")
    try:
        target = install(Path.home(), **vars(args))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if target:
        print("Painel instalado em", target)
        if args.voice or args.source:
            for name in ("arecord", "whisper-cli"):
                if not shutil.which(name):
                    print("Em falta para voz", name)
    else:
        print("Programa removido. Modelos e dados pessoais preservados.")


if __name__ == "__main__":
    main()
