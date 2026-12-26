"""Diagnóstico por SSH sem alterar o sistema nem capturar áudio."""

import os
import pwd
import shutil
import subprocess
import sys
from pathlib import Path


def query(*args):
    try:
        proc = subprocess.run(
            args,
            check=False,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=4,
            text=True,
            errors="replace",
            env=dict(os.environ, LC_ALL="C"),
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return proc.stdout if proc.returncode == 0 else None


def flag(value):
    return "sim" if value else "não"


def sessions(uid):
    listing = query("loginctl", "list-sessions", "--no-legend", "--no-pager")
    if listing is None:
        return "loginctl indisponível"
    result = []
    for line in listing.splitlines():
        fields = line.split()
        if len(fields) < 2 or fields[1] != str(uid) or not fields[0].isalnum():
            continue
        props = query(
            "loginctl",
            "show-session",
            fields[0],
            "-p",
            "Type",
            "-p",
            "Active",
            "-p",
            "Remote",
        )
        data = dict(s.split("=", 1) for s in (props or "").splitlines() if "=" in s)
        if data.get("Remote") == "no" and data.get("Type") in ("x11", "wayland", "tty"):
            result.append(
                data["Type"] + (" ativa" if data.get("Active") == "yes" else " inativa")
            )
    return ", ".join(result) or "sem sessão local detetada"


def main():
    print("CAMÕES · Acer · Alpha 10")
    print(
        "Python",
        sys.version.split()[0],
        "· Arch",
        flag(Path("/etc/arch-release").exists()),
    )
    try:
        user = pwd.getpwnam("adega-kiosk")
    except KeyError:
        user = None
    uid = user.pw_uid if user else os.getuid()
    same = uid == os.getuid()
    print("Conta adega-kiosk", flag(user), "· SSH nessa conta", flag(user and same))
    print("Sessão", sessions(uid))
    for name in ("session.py", "launcher.py"):
        print(
            "/opt/adega-kiosk-pilot/" + name,
            flag(Path("/opt/adega-kiosk-pilot", name).is_file()),
        )
    processes = query("ps", "-u", str(uid), "-o", "args=")
    if processes is not None:
        print(
            "Processos da conta",
            " ".join(
                f"{name}={flag(any(Path(word).name == name for line in processes.splitlines() for word in line.split()[:3]))}"
                for name in ("session.py", "launcher.py", "xfwm4", "camoes-sala")
            ),
        )
    for name in (
        "git",
        "systemd-run",
        "arecord",
        "whisper-cli",
        "espeak-ng",
        "pactl",
        "wpctl",
        "wmctrl",
        "flatpak",
        "steam",
        "lutris",
        "retroarch",
    ):
        print(name, flag(shutil.which(name)))
    print(
        "Tk",
        flag(query(sys.executable, "-I", "-B", "-c", "import tkinter") is not None),
    )
    cards = query("arecord", "-l")
    print(
        "Entradas ALSA visíveis por SSH",
        sum(line.startswith("card ") for line in cards.splitlines())
        if cards is not None
        else "por confirmar",
    )
    if same:
        print(
            "Serviços de utilizador acessíveis",
            flag(query("systemctl", "--user", "show", "-p", "Version") is not None),
        )
        print("Servidor de áudio acessível", flag(query("pactl", "info") is not None))
        print(
            "Painel instalado", flag((Path.home() / ".local/bin/camoes-sala").is_file())
        )
    print(
        "Spotify Flatpak visível por SSH",
        flag(query("flatpak", "info", "com.spotify.Client") is not None),
    )
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith(("MemTotal:", "MemAvailable:")):
            print(line.split()[0].rstrip(":"), int(line.split()[1]) // 1024, "MiB")
    print("Fim do diagnóstico")


if __name__ == "__main__":
    main()
