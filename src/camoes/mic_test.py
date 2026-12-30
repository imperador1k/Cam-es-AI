"""Ensaio único com medição do sinal em memória. Sem alterações ao misturador."""

import math
import os
import subprocess
from array import array

from .voice import FRAME, RATE, NoSpeech, record, speech


def measure(pcm, threshold=250, *, emit=print):
    if len(pcm) < FRAME or len(pcm) % 2:
        raise ValueError("Captação incompleta. Verifica a entrada ALSA.")
    frames = [pcm[i : i + FRAME] for i in range(0, len(pcm), FRAME)]
    levels = []
    peak = 0
    for frame in frames:
        samples = array("h", frame)
        levels.append(math.sqrt(sum(x * x for x in samples) / len(samples)))
        peak = max(peak, max(map(abs, samples)))
    count = sum(x > threshold for x in levels)
    emit(
        f"Sinal · {len(pcm) / (2 * RATE):.1f} s · pico {peak}/32768 · RMS máximo {max(levels):.0f} · {count}/{len(frames)} blocos acima de {threshold}"
    )
    if not peak:
        raise NoSpeech("Silêncio digital. Verifica a entrada selecionada e o mute.")
    if not count:
        raise NoSpeech("Sinal abaixo do limiar. Confirma o ganho e testa mais perto.")
    if peak >= 32767:
        emit("Pico no limite. Pode haver saturação.")
    if count == len(frames):
        emit("Sinal contínuo. Testa com a televisão em silêncio.")
    speech(frames, threshold)
    # O ensaio conserva a frase inteira mesmo que um ruído tenha surgido antes.
    return pcm


def capture(device="default", threshold=250):
    if device == "acer":
        print("Acer · entrada analógica · diz «Lista de comandos» agora.", flush=True)
        return measure(record(device, threshold, full=True), threshold)
    env = dict(os.environ, LC_ALL="C")
    print(
        f"ALSA · {device} · sete segundos. Fala agora · Lista de comandos", flush=True
    )
    try:
        proc = subprocess.run(
            [
                "arecord",
                "-q",
                "-D",
                device,
                "-r",
                str(RATE),
                "-c",
                "1",
                "-f",
                "S16_LE",
                "-t",
                "raw",
                "-d",
                "7",
            ],
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=10,
            env=env,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ValueError("ALSA sem resposta após 10 s.") from exc
    if proc.returncode:
        reason = proc.stderr.decode(errors="replace").strip().splitlines()
        detail = ascii(reason[-1][:160]) if reason else str(proc.returncode)
        raise ValueError(f"Falha ao abrir ou ler a entrada ALSA · {detail}")
    return measure(proc.stdout, threshold)


def source_status():
    """Consulta a entrada predefinida do servidor. ALSA pode usar outra rota."""

    def query(*args):
        try:
            proc = subprocess.run(
                ["pactl", *args],
                capture_output=True,
                stdin=subprocess.DEVNULL,
                env=dict(os.environ, LC_ALL="C"),
                timeout=3,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return b""
        return proc.stdout.strip() if not proc.returncode else b""

    source = query("get-default-source")
    if not source:
        return "Entrada PipeWire/PulseAudio por confirmar."
    muted = query("get-source-mute", "@DEFAULT_SOURCE@")
    kind = (
        "monitor da saída de áudio"
        if source.endswith(b".monitor")
        else "fonte de entrada"
    )
    state = {b"Mute: yes": "silenciada", b"Mute: no": "sem mute"}.get(
        muted, "mute desconhecido"
    )
    return f"PipeWire/PulseAudio · {kind} · {state}"
