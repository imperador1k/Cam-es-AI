"""Atualização manual do painel da sala para a conta do quiosque."""

import argparse
import fcntl
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REMOTE = "https://github.com/imperador1k/Cam-es-AI.git"
HEADER = b"#!/usr/bin/env python3\n# CAMOES-SALA-v1\n"


def run(root, *args, **kwargs):
    return subprocess.run(args, cwd=root, check=True, timeout=120, **kwargs)


def git(root, *args):
    return run(
        root,
        "git",
        *args,
        stdout=subprocess.PIPE,
        text=True,
        env=dict(os.environ, GIT_TERMINAL_PROMPT="0"),
    ).stdout.strip()


def identify(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"Destino inválido · {path.name}")
    if not path.exists():
        return "ausente"
    with path.open("rb") as stream:
        if stream.read(len(HEADER)) != HEADER:
            raise ValueError(f"Programa desconhecido · {path.name}")
    with zipfile.ZipFile(path) as app:
        return app.comment.decode("ascii") or "anterior à Alpha 12"


def smoke(path, temp):
    env = dict(os.environ, HOME=str(temp))
    run(
        temp,
        sys.executable,
        "-I",
        "-B",
        str(path),
        "--help",
        stdout=subprocess.DEVNULL,
        env=env,
    )
    run(
        temp,
        sys.executable,
        "-I",
        "-B",
        "-c",
        "import sys; sys.path.insert(0,sys.argv[1]); import camoes.tv; "
        "from camoes.assistant import Assistant; "
        "raise SystemExit(Assistant().request('Lista de comandos')['status'] != 'help')",
        str(path),
        env=env,
    )


def deploy(root, home, action):
    bindir = home / ".local/bin"
    bindir.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = bindir / "camoes-sala"
    previous = bindir / "camoes-sala.anterior"
    with (
        (bindir / ".camoes.lock").open("a") as lock,
        tempfile.TemporaryDirectory(dir=bindir) as directory,
    ):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        current = identify(target)
        backup = identify(previous)
        print("Painel", current, "· reserva", backup, flush=True)
        temp = Path(directory)
        if action == "voltar":
            if backup == "ausente":
                raise ValueError("Não existe uma versão anterior.")
            staged = temp / "restore"
            shutil.copy2(previous, staged)
            smoke(staged, temp)
            staged.replace(target)
            print("Painel reposto. Volta a abri-lo.")
            return
        if git(root, "remote", "get-url", "origin") != REMOTE:
            raise ValueError("Origem Git inesperada.")
        git(root, "fetch", "--quiet", "--no-tags", "origin", "refs/heads/main")
        revision = git(root, "rev-parse", "FETCH_HEAD^{commit}")
        print("GitHub", revision)
        if action == "ver":
            return
        if git(root, "status", "--porcelain"):
            raise ValueError("Há alterações locais. Mantive a instalação atual.")
        git(root, "merge-base", "--is-ancestor", "HEAD", revision)
        if current == revision:
            print("Já tens esta versão.")
            return
        source = temp / "source"
        git(root, "worktree", "add", "--quiet", "--detach", str(source), revision)
        try:
            run(
                source,
                sys.executable,
                "-I",
                "-B",
                "scripts/install.py",
                env=dict(os.environ, HOME=str(temp)),
                stdout=subprocess.DEVNULL,
            )
            staged = temp / ".local/bin/camoes-sala"
            with zipfile.ZipFile(staged, "a") as app:
                app.comment = revision.encode("ascii")
            smoke(staged, temp)
        finally:
            git(root, "worktree", "remove", str(source))
        if current != "ausente":
            shutil.copy2(target, temp / "previous")
            (temp / "previous").replace(previous)
        git(root, "checkout", "--quiet", "--detach", revision)
        staged.replace(target)
        print("Painel atualizado. Volta a abri-lo.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", nargs="?", choices=("atualizar", "ver", "voltar"), default="atualizar"
    )
    try:
        if os.getuid() == 0:
            raise ValueError("Usa a conta do quiosque.")
        deploy(
            Path.home() / ".local/share/camoes/projeto",
            Path.home(),
            parser.parse_args().action,
        )
    except (OSError, ValueError, zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
