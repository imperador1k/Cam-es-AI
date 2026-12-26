"""Guia temporário no gestor systemd do utilizador da sala."""

import argparse
import os
import subprocess
from pathlib import Path

UNIT = "camoes-guia.service"


def command(action, env, home):
    ctl = ["systemctl", "--user"]
    if action == "show":
        return [*ctl, "kill", "--signal=USR1", "--kill-whom=main", UNIT]
    if action in ("stop", "status"):
        return [*ctl, action, UNIT, "--no-pager"]
    if action != "start" or not env.get("DISPLAY", "").startswith(":"):
        raise ValueError("Inicia o guia na sessão X11 local do ADEGA.")
    app = home / ".local/bin/camoes-sala"
    if not os.access(app, os.X_OK):
        raise ValueError("Instala primeiro o painel da Alpha 10.")
    args = [
        "systemd-run",
        "--user",
        "--collect",
        "--unit=" + UNIT,
        "--property=Type=notify",
        "--property=TimeoutStartSec=8",
        "--property=NoNewPrivileges=yes",
        "--property=Nice=10",
        "--setenv=DISPLAY=" + env["DISPLAY"],
        "--setenv=XAUTHORITY=" + (env.get("XAUTHORITY") or str(home / ".Xauthority")),
    ]
    return [*args, str(app), "--overlay-service"]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "show", "stop", "status"])
    try:
        args = command(parser.parse_args(argv).action, os.environ, Path.home())
        raise SystemExit(subprocess.run(args, check=False, timeout=12).returncode)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))
