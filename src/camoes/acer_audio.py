"""Rota explícita para o microfone analógico do Acer através do servidor Pulse."""

import os
import subprocess

SOURCE = "alsa_input.pci-0000_00_1f.3.analog-stereo"


def route(device):
    env = dict(os.environ, LC_ALL="C")
    if device != "acer":
        return device, env
    try:
        mute = subprocess.run(
            ["pactl", "get-source-mute", SOURCE],
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=3,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError(
            "Não encontrei a entrada analógica do Acer. Verifica pactl list short sources na conta do quiosque."
        ) from exc
    if mute != b"Mute: no":
        raise ValueError(
            "Entrada do Acer silenciada ou estado desconhecido. Verifica o microfone no misturador."
        )
    env["PULSE_SOURCE"] = SOURCE
    return "pulse", env
