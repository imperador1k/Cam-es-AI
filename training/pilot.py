"""Avaliação posterior ao treino. Nenhuma previsão é enviada ao painel."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
from finetune import Detector, encode
from neural import DATA, logits
from safetensors.torch import load_file
from speech import LABELS, load_speech, metrics, pilot_samples
from train import package

PILOT = DATA.with_name("pilot.csv")


def run(cache, out):
    torch.set_num_threads(2)
    manifest = json.loads((out / "manifest.json").read_text())
    for name in ("neural.json", "neural.csv", "speech.safetensors"):
        if hashlib.sha256((out / name).read_bytes()).hexdigest() != manifest[name]:
            raise ValueError("Ficheiro alterado.")
    report = json.loads((out / "neural.json").read_text())
    if (
        report["sha256"] != hashlib.sha256(DATA.read_bytes()).hexdigest()
        or report["labels"] != list(LABELS)
        or report["depth"] not in (1, 2, 4)
    ):
        raise ValueError("Conjunto ou modelo incompatível.")
    groups = load_speech(DATA)
    original = groups["test"] + groups["unseen"]
    pilot = pilot_samples(DATA, PILOT)
    phrases = [text for text, _ in original + pilot]
    blocks, x, m = encode(phrases, cache, torch.device("cpu"), report["depth"])
    net = Detector(blocks, len(LABELS))
    net.load_state_dict(load_file(out / "speech.safetensors"))
    guess = np.asarray(LABELS)[logits(net, x, m).argmax(dim=1).numpy()]
    with (out / "neural.csv").open(encoding="utf-8") as file:
        stored = [
            (r["text"], r["expected"], r["prediction"]) for r in csv.DictReader(file)
        ]
    if stored != [(text, label, guess[i]) for i, (text, label) in enumerate(original)]:
        raise ValueError("As previsões do treino não foram reproduzidas na CPU.")
    result = guess[len(original) :]
    summary = metrics(np.asarray([label for _, label in pilot]), result)
    summary.update(
        replayed=len(original),
        size=len(pilot),
        labels=LABELS,
        sha256=hashlib.sha256(PILOT.read_bytes()).hexdigest(),
    )
    path = out / "pilot.json"
    path.write_text(json.dumps(summary, indent=2) + "\n")
    table = out / "pilot.csv"
    with table.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["text", "expected", "prediction"])
        writer.writerows((text, label, g) for (text, label), g in zip(pilot, result))
    package(
        out,
        [
            out / "neural.json",
            out / "neural.csv",
            out / "speech.safetensors",
            path,
            table,
        ],
    )
    print(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=Path("artifacts/cache"))
    parser.add_argument("--out", type=Path, default=Path("artifacts/neural"))
    args = parser.parse_args()
    run(args.cache, args.out)
