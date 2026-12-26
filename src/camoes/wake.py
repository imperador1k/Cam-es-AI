"""Detetor local opcional. A palavra apenas abre o microfone de pedido."""

import json
from pathlib import Path

from .voice import RATE, NoSpeech, record

WORDS = ["ó camões", "camões", "ajuda", "lista de comandos", "baixa o volume", "[unk]"]


class Detector:
    def __init__(self, path):
        import vosk

        if not Path(path, "final.mdl").is_file():
            raise ValueError("Modelo Vosk inválido.")
        vosk.SetLogLevel(-1)
        self.model = vosk.Model(str(path))
        if self.model.vosk_model_find_word("camões") < 0:
            raise ValueError("Falta a palavra Camões no modelo.")
        self.recognizer = vosk.KaldiRecognizer

    def matches(self, pcm):
        decoder = self.recognizer(
            self.model, RATE, json.dumps(WORDS, ensure_ascii=False)
        )
        decoder.AcceptWaveform(pcm)
        return json.loads(decoder.FinalResult()).get("text") in ("ó camões", "camões")


def wait_for_call(detector, args, stop):
    while not stop.is_set():
        try:
            audio = record(args.device, args.threshold, stop)
        except NoSpeech:
            continue
        if not stop.is_set() and detector.matches(audio):
            return True
    return False
