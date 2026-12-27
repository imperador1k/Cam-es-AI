"""Consultas locais de leitura. Nenhum argumento provém da transcrição."""

import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path


def read(path):
    try:
        return path.read_text().strip()
    except (OSError, UnicodeError):
        return ""


def memory():
    values = dict(
        re.findall(
            r"^(MemTotal|MemAvailable):\s+(\d+) kB",
            read(Path("/proc/meminfo")),
            re.MULTILINE,
        )
    )
    free, total = int(values["MemAvailable"]), int(values["MemTotal"])
    if not 0 <= free <= total or not total:
        raise ValueError
    return f"RAM · {free // 1024} MiB disponíveis de {total // 1024} MiB"


def disk():
    info = shutil.disk_usage(Path.home())
    return f"Disco da conta · {info.free / 2**30:.1f} GiB livres de {info.total / 2**30:.1f} GiB"


def ticks():
    with Path("/proc/stat").open() as stream:
        fields = stream.readline().split()
    if not fields or fields[0] != "cpu" or len(fields) < 6:
        raise ValueError
    counters = list(map(int, fields[1:9]))
    return sum(counters), sum(counters[3:5])


def cpu():
    total, idle = ticks()
    time.sleep(0.35)
    end, rest = ticks()
    if end <= total or not 0 <= rest - idle <= end - total:
        raise ValueError
    return f"Uso do processador · {100 * (1 - (rest - idle) / (end - total)):.0f}%"


def temperature():
    values = []
    for folder in Path("/sys/class/hwmon").glob("hwmon*"):
        if read(folder / "name") not in {
            "coretemp",
            "k10temp",
            "zenpower",
            "cpu_thermal",
        }:
            continue
        for sensor in folder.glob("temp*_input"):
            value = read(sensor)
            if value.isdecimal() and 0 < int(value) < 130000:
                values.append(int(value))
    if not values:
        for folder in Path("/sys/class/thermal").glob("thermal_zone*"):
            if read(folder / "type") in {"x86_pkg_temp", "cpu-thermal", "cpu_thermal"}:
                value = read(folder / "temp")
                if value.isdecimal() and 0 < int(value) < 130000:
                    values.append(int(value))
    if not values:
        raise ValueError
    return f"Processador · {max(values) / 1000:.0f} °C no sensor mais quente"


def battery():
    for folder in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        capacity = read(folder / "capacity")
        if capacity.isdecimal() and 0 <= int(capacity) <= 100:
            state = {
                "Charging": "a carregar",
                "Discharging": "a descarregar",
                "Full": "carregada",
                "Not charging": "sem carregar",
            }.get(read(folder / "status"))
            return f"Bateria · {capacity}%" + (f" · {state}" if state else "")
    raise ValueError


def query(*args):
    try:
        proc = subprocess.run(
            args,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=2,
            env=dict(os.environ, LC_ALL="C"),
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.decode("utf-8", errors="replace").strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return ""


def volume():
    output = query("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@")
    match = re.fullmatch(r"Volume:\s*([0-9]+(?:\.[0-9]+)?)(\s+\[MUTED\])?", output)
    if not match:
        raise ValueError
    return f"Volume · {float(match[1]) * 100:.0f}%" + (
        " · em silêncio" if match[2] else ""
    )


def property_value(key):
    raw = query(
        "busctl",
        "--user",
        "--auto-start=no",
        "--json=short",
        "get-property",
        "org.mpris.MediaPlayer2.spotify",
        "/org/mpris/MediaPlayer2",
        "org.mpris.MediaPlayer2.Player",
        key,
    )
    if not raw:
        return None
    data = json.loads(raw)
    return data.get("data") if isinstance(data, dict) else None


def clean(text):
    if not isinstance(text, str):
        return ""
    return " ".join("".join(c if c.isprintable() else " " for c in text).split())[:48]


def track():
    data = property_value("Metadata")
    if not isinstance(data, dict):
        return ""

    def field(name):
        item = data.get("xesam:" + name)
        return item.get("data") if isinstance(item, dict) else None

    title = clean(field("title"))
    artists = field("artist")
    artist = clean(artists[0]) if isinstance(artists, list) and artists else ""
    return " — ".join(x for x in (title, artist) if x)


def spotify(details=True):
    state = property_value("PlaybackStatus")
    label = (
        {"Playing": "a tocar", "Paused": "em pausa", "Stopped": "parado"}.get(state)
        if isinstance(state, str)
        else None
    )
    if not label:
        if query("flatpak", "info", "--show-ref", "com.spotify.Client") or shutil.which(
            "spotify"
        ):
            return "Spotify instalado · reprodução por confirmar"
        return "Spotify · instalação e reprodução por confirmar"
    result = "Spotify · " + label
    if details and state in ("Playing", "Paused"):
        try:
            title = track()
        except (ValueError, RecursionError):
            title = ""
        if title:
            result += " · " + title
    return result


READINGS = {
    "system.ram": ("RAM", memory),
    "system.disk": ("Disco", disk),
    "system.cpu": ("Uso do processador", cpu),
    "system.temperature": ("Temperatura do processador", temperature),
    "system.battery": ("Bateria", battery),
    "audio.level": ("Volume", volume),
    "media.spotify": ("Spotify", spotify),
}


def describe(action, *, details=True):
    label, reader = READINGS[action]
    try:
        return spotify(False) if action == "media.spotify" and not details else reader()
    except (KeyError, ValueError, OSError, RecursionError):
        return label + " · leitura indisponível"


def report():
    print("CAMÕES · Estado local · apenas leitura")
    for action in READINGS:
        print(describe(action, details=False))
