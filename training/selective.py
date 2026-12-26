"""Avaliação seletiva. O limiar depende apenas da calibração."""

import csv
from pathlib import Path

import numpy as np


def extend(groups, normalize, path: Path):
    seen = {normalize(text) for rows in groups.values() for text, _ in rows}
    labels = {label for _, label in groups["train"]}
    families = {}
    groups.update(calibration=[], holdout=[])
    with path.open(encoding="utf8") as file:
        for row in csv.DictReader(file):
            split, family, label, text = (
                row[key] for key in ("split", "family", "label", "text")
            )
            key = normalize(text)
            if (
                split not in {"train", "calibration", "holdout", "challenge"}
                or not family
                or families.setdefault(family, split) != split
                or label not in labels
                or not key
                or key in seen
            ):
                raise ValueError(
                    f"Exemplo inválido, repetido ou família partilhada: {row}"
                )
            seen.add(key)
            groups.setdefault(split, []).append((text, label))
    for split in ("calibration", "holdout"):
        if {label == "ignorar" for _, label in groups[split]} != {True, False}:
            raise ValueError(f"Faltam pedidos ou negativos em {split}")


def counts(truth, predicted):
    valid = truth != "ignorar"
    accepted = predicted != "ignorar"
    return {
        "positive": int(valid.sum()),
        "negative": int((~valid).sum()),
        "correct_positive": int(((truth == predicted) & valid).sum()),
        "false_positive": int((~valid & accepted).sum()),
        "rejected_positive": int((valid & ~accepted).sum()),
        "wrong_positive": int((valid & accepted & (truth != predicted)).sum()),
    }


def calibrate(truth, raw, scores):
    # Cada falso positivo custa duas intenções corretas. Empates favorecem menos FP.
    def rank(t):
        result = counts(truth, np.where(scores >= t, raw, "ignorar"))
        return (
            result["correct_positive"] - 2 * result["false_positive"],
            -result["false_positive"],
            -t,
        )

    return float(max(np.arange(101) / 100, key=rank))


def evaluate(groups, raw, scores, path):
    truth = np.array([label for group in groups.values() for _, label in group])
    offset = 0
    slices = {}
    for split, rows in groups.items():
        slices[split] = slice(offset, offset + len(rows))
        offset += len(rows)
    cal = slices["calibration"]
    threshold = calibrate(truth[cal], raw[cal], scores[cal])
    selected = np.where(scores >= threshold, raw, "ignorar")
    report = {"threshold": threshold}
    with path.open("w", encoding="utf8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["split", "text", "expected", "raw", "score", "prediction"])
        for split, s in slices.items():
            if split == "train":
                continue
            report[split] = {
                "raw": counts(truth[s], raw[s]),
                "selected": counts(truth[s], selected[s]),
            }
            for (text, label), guess, score, choice in zip(
                groups[split], raw[s], scores[s], selected[s]
            ):
                writer.writerow([split, text, label, guess, float(score), choice])
    return report
