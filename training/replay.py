"""Reproduz em CPU os dois modelos do ZIP rápido sem instalar pesos no painel."""

import argparse
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

FILES = {
    "pedidos": [
        "detector.csv",
        "detector.json",
        "detector.safetensors",
        "features.json",
        "metrics.json",
        "speech.csv",
        "speech.json",
        "tfidf.csv",
        "tfidf.npz",
        "tfidf_selection.csv",
    ],
    "enunciados": [
        "neural.json",
        "neural.csv",
        "speech.safetensors",
        "pilot.json",
        "pilot.csv",
    ],
}


def unpack(path, root):
    expected = {
        f"{d}/{n}" for d, names in FILES.items() for n in names + ["manifest.json"]
    }
    with zipfile.ZipFile(path) as archive:
        if set(archive.namelist()) != expected or len(archive.infolist()) != len(
            expected
        ):
            raise ValueError("Conteúdo incompatível com o notebook rápido.")
        if sum(item.file_size for item in archive.infolist()) > 80 * 1024**2:
            raise ValueError("Arquivo demasiado grande.")
        for folder, names in FILES.items():
            dest = root / folder
            dest.mkdir()
            manifest = archive.read(f"{folder}/manifest.json")
            hashes = json.loads(manifest)
            if set(hashes) != set(names):
                raise ValueError("Manifesto incompatível.")
            (dest / "manifest.json").write_bytes(manifest)
            for name in names:
                data = archive.read(f"{folder}/{name}")
                if hashlib.sha256(data).hexdigest() != hashes[name]:
                    raise ValueError(f"Falhou a verificação de {name}")
                (dest / name).write_bytes(data)


def replay(root, cache):
    import numpy as np
    import torch
    from finetune import Detector, encode
    from neural import logits
    from pilot import run
    from predict import Classifier
    from safetensors.torch import load_file
    from selective import evaluate
    from speech import metrics
    from train import load

    folder = root / "pedidos"
    speech = root / "enunciados"
    subprocess.run(
        [sys.executable, str(Path(__file__).with_name("verify.py")), str(folder)],
        check=True,
    )
    pilot = (speech / "pilot.csv").read_bytes()
    summary = json.loads((speech / "pilot.json").read_text())
    run(cache, speech)
    if pilot != (speech / "pilot.csv").read_bytes() or summary != json.loads(
        (speech / "pilot.json").read_text()
    ):
        raise ValueError("O ensaio de sala diverge.")
    report = json.loads((speech / "neural.json").read_text())
    with (speech / "neural.csv").open() as file:
        rows = list(csv.DictReader(file))
    for split in ("test", "unseen"):
        part = [r for r in rows if r["split"] == split]
        result = metrics(
            *(np.array([r[k] for r in part]) for k in ("expected", "prediction"))
        )
        if result != report[split]:
            raise ValueError(f"Métricas divergentes em {split}")
        print(
            split,
            result["correct"],
            "/",
            len(part),
            "falsas ordens",
            result["false_commands"],
        )

    groups = load()
    del groups["train"]
    texts = [text for group in groups.values() for text, _ in group]
    raw = Classifier(folder).predict(texts)
    report = json.loads((folder / "detector.json").read_text())
    if report["depth"] != 2:
        raise ValueError("Esperava duas camadas.")
    blocks, states, mask = encode(texts, cache, torch.device("cpu"), 2)
    net = Detector(blocks)
    net.load_state_dict(load_file(folder / "detector.safetensors"))
    scores = logits(net, states, mask).softmax(1)[:, 1].numpy()
    result = evaluate(groups, raw, scores, root / "cpu.csv")
    if any(report[k] != v for k, v in result.items()):
        raise ValueError("A calibração ou as métricas do detetor divergem.")
    with (folder / "detector.csv").open() as saved, (root / "cpu.csv").open() as cpu:
        for a, b in zip(csv.DictReader(saved), csv.DictReader(cpu), strict=True):
            if (
                not np.isclose(float(a.pop("score")), float(b.pop("score")), atol=1e-5)
                or a != b
            ):
                raise ValueError("Previsão divergente no detetor.")
    print(len(texts), "decisões do detetor reproduzidas em CPU")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("--cache", type=Path, default=Path("artifacts/cache"))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        unpack(args.zip, Path(temp))
        replay(Path(temp), args.cache)
