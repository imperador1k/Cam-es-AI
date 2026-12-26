"""Afina o MiniLM para quatro tipos de enunciado. Só para avaliação offline."""

import argparse
import csv
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import torch
from finetune import Detector, encode, fit
from safetensors.torch import load_file, save_file
from speech import LABELS, load_speech, metrics
from train import ROOT, package

DATA = ROOT / "datasets/speech.csv"


@torch.no_grad()
def logits(net, states, mask):
    net.eval()
    result = torch.cat(
        [net(states[i : i + 32], mask[i : i + 32]) for i in range(0, len(states), 32)]
    )
    if not torch.isfinite(result).all():
        raise ValueError("Saída neuronal inválida.")
    return result


def run(cache, out, depth):
    start = time.monotonic()
    out.mkdir(exist_ok=True, parents=True)
    torch.set_num_threads(2)
    torch.manual_seed(77)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    groups = load_speech(DATA)
    train, truth = zip(*groups["train"])
    block, states, mask = encode(train, cache, device, depth)
    net = Detector(block, len(LABELS)).to(device)
    y = torch.tensor([LABELS.index(label) for label in truth], device=device)
    history = fit(net, states, mask, y, epochs=8)
    weights = out / "speech.safetensors"
    save_file(net.state_dict(), weights)
    # Os dois conjuntos de avaliação só entram depois de terminar o treino.
    texts, expected = zip(*(groups["test"] + groups["unseen"]))
    fresh, x, m = encode(texts, cache, device, depth)
    reference = logits(net, x, m)
    restored = Detector(fresh, len(LABELS)).to(device)
    restored.load_state_dict(load_file(weights))
    actual = logits(restored, x, m)
    torch.testing.assert_close(actual, reference)
    guesses = np.asarray(LABELS)[actual.argmax(dim=1).cpu().numpy()]
    report = {
        "labels": LABELS,
        "train": len(y),
        "seed": 77,
        "depth": depth,
        "epochs": len(history),
        "training_loss": history,
        "device": str(device),
        "torch": str(torch.__version__),
        "parameters": sum(p.numel() for p in net.parameters()),
        "sha256": hashlib.sha256(DATA.read_bytes()).hexdigest(),
        "verified": len(guesses),
        "peak_cuda_bytes": torch.cuda.max_memory_allocated()
        if device.type == "cuda"
        else None,
        "seconds": round(time.monotonic() - start, 2),
    }
    predictions = out / "neural.csv"
    with predictions.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["split", "text", "expected", "prediction"])
        offset = 0
        for split in ("test", "unseen"):
            end = offset + len(groups[split])
            report[split] = metrics(
                np.asarray(expected[offset:end]), guesses[offset:end]
            )
            writer.writerows(
                (split, text, label, guess)
                for (text, label), guess in zip(groups[split], guesses[offset:end])
            )
            offset = end
    path = out / "neural.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    package(out, [weights, path, predictions])
    print(report)


def inspect(cache, out, text):
    torch.set_num_threads(2)
    manifest = json.loads((out / "manifest.json").read_text())
    for name in ("neural.json", "speech.safetensors"):
        if hashlib.sha256((out / name).read_bytes()).hexdigest() != manifest[name]:
            raise ValueError(f"Ficheiro alterado — {name}")
    report = json.loads((out / "neural.json").read_text())
    if report["depth"] not in (1, 2, 4) or report["labels"] != list(LABELS):
        raise ValueError("Configuração incompatível.")
    blocks, x, m = encode([text], cache, torch.device("cpu"), report["depth"])
    net = Detector(blocks, len(LABELS))
    net.load_state_dict(load_file(out / "speech.safetensors"))
    values = logits(net, x, m)[0]
    return {
        "label": LABELS[int(values.argmax())],
        "scores": dict(zip(LABELS, values.softmax(0).tolist())),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=Path("artifacts/cache"))
    parser.add_argument("--out", type=Path, default=Path("artifacts/neural"))
    parser.add_argument("--depth", type=int, choices=[1, 2, 4], default=2)
    parser.add_argument(
        "--text", help="Classificar uma frase com os pesos já guardados"
    )
    args = parser.parse_args()
    if args.text is not None:
        print(json.dumps(inspect(args.cache, args.out, args.text), ensure_ascii=False))
    else:
        run(args.cache, args.out, args.depth)
