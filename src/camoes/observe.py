"""Observação local da sessão X11. Títulos, endereços e áudio não saem do quiosque."""

import json
import re
import shutil
import subprocess
import sys
import time

from .status import query

FIREFOX = "/opt/adega-kiosk-pilot/firefox-restricted/firefox"
CLASSES = {
    "youtube": "firefox",
    "rtp": "firefox",
    "radio": "firefox",
    "steam": "steam",
    "kodi": "kodi",
    "lutris": "lutris",
    "retroarch": "retroarch",
    "spotify": "spotify",
}


def windows(baseline=None):
    if shutil.which("xprop"):
        data = query("xprop", "-root", "_NET_CLIENT_LIST")
        if data.startswith("_NET_CLIENT_LIST(WINDOW)"):
            ids = {int(i, 16) for i in re.findall(r"0x[0-9a-fA-F]{1,8}\b", data)}
            if baseline is None:
                return dict.fromkeys(ids, ())
            result = {}
            for window in sorted(ids - baseline)[:16]:
                prop = query("xprop", "-id", hex(window), "WM_CLASS")
                result[window] = [
                    name.lower().encode() for name in re.findall(r'"([^"]+)"', prop)
                ]
            return result
    return wmctrl_windows()


def wmctrl_windows():
    try:
        data = subprocess.run(
            ["wmctrl", "-lx"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=1,
            check=True,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    result = {}
    for line in data.splitlines():
        fields = line.split(None, 3)
        if len(fields) < 3 or not re.fullmatch(rb"0x[0-9a-fA-F]{1,8}", fields[0]):
            continue
        result[int(fields[0], 16)] = fields[2].lower().split(b".")
    return result


def volume():
    raw = query("pactl", "get-sink-volume", "@DEFAULT_SINK@")
    return max((int(n) for n in re.findall(r"(\d+)%", raw)), default=None)


def inspect(app, before=None):
    if app == "diagnostico":
        return {
            "x11": windows() is not None,
            "xprop": bool(shutil.which("xprop")),
            "wmctrl": bool(shutil.which("wmctrl")),
            "firefox": bool(shutil.which(FIREFOX)),
            "volume": volume(),
        }
    if app == "volume":
        return {"volume": volume()}
    if app not in CLASSES:
        return {}
    kind = CLASSES[app].encode()
    if before is None:
        current = windows()
        return {} if current is None else {"ids": sorted(current)}
    if not isinstance(before, list) or not all(type(i) is int for i in before):
        return {}
    end = time.monotonic() + 7
    baseline = set(before)
    previous = set()
    seen = False
    while True:
        current = windows(baseline)
        if current is None:
            return {}
        new = {
            i for i, classes in current.items() if i not in baseline and kind in classes
        }
        if new & previous:
            return {"window": "new"}
        seen |= bool(new)
        previous = new
        if time.monotonic() >= end:
            return {"window": "brief" if seen else "unknown"}
        time.sleep(0.35)


def main():
    request = json.loads(sys.stdin.readline(32769))
    print(json.dumps(inspect(request["app"], request.get("before"))))
