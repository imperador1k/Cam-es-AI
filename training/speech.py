"""Compara classificadores do tipo de enunciado em famílias reservadas."""

import csv
import hashlib
import json
import unicodedata
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.pipeline import FeatureUnion

LABELS = ("command", "question", "conversation", "negation")


def example_key(text):
    return "".join(
        c for c in unicodedata.normalize("NFD", text.casefold()) if c.isalnum()
    )


def load_speech(path: Path):
    groups = {"train": [], "test": [], "unseen": []}
    seen = set()
    families = {}
    with path.open(encoding="utf8") as file:
        for row in csv.DictReader(file, delimiter=";"):
            split, family = row["split"], row["family"]
            if (
                split not in groups
                or not family
                or families.setdefault(family, split) != split
            ):
                raise ValueError("Família ou divisão inválida")
            for label in LABELS:
                text = row[label].strip()
                key = example_key(text)
                if not key or key in seen:
                    raise ValueError("Frase vazia ou repetida")
                seen.add(key)
                groups[split].append((text, label))
    return groups


def metrics(expected, got):
    return {
        "correct": int((got == expected).sum()),
        "macro_f1": float(
            f1_score(expected, got, labels=LABELS, average="macro", zero_division=0)
        ),
        "confusion": confusion_matrix(expected, got, labels=LABELS).tolist(),
        "false_commands": int(((expected != "command") & (got == "command")).sum()),
    }


def opening(text):
    return " ".join(text.casefold().split()[:2])


def compare(root, out, encoder=None):
    rows = load_speech(root / "datasets/speech.csv")
    train, y = zip(*rows["train"])
    test, truth = zip(*(rows["test"] + rows["unseen"]))
    boundary = len(rows["test"])
    vectorizer = TfidfVectorizer(
        analyzer="char_wb", ngram_range=(3, 5), strip_accents="unicode"
    )
    features = {"tfidf": (vectorizer.fit_transform(train), vectorizer.transform(test))}
    positional = FeatureUnion(
        [
            ("characters", vectorizer),
            (
                "opening",
                TfidfVectorizer(
                    preprocessor=opening,
                    token_pattern=r"(?u)\b\w+\b",
                    ngram_range=(1, 2),
                ),
            ),
        ]
    )
    features["opening"] = (positional.fit_transform(train), positional.transform(test))
    if encoder:
        from encoder import embed

        features["minilm"] = (embed(train, encoder), embed(test, encoder))
    report = {
        "labels": LABELS,
        "train": len(y),
        "test": boundary,
        "unseen": len(truth) - boundary,
        "sha256": hashlib.sha256(
            (root / "datasets/speech.csv").read_bytes()
        ).hexdigest(),
    }
    predictions = {}
    for name, (x, xt) in features.items():
        clf = LogisticRegression(C=10, random_state=77, max_iter=500).fit(x, y)
        guess = clf.predict(xt)
        predictions[name] = guess
        for split, selection in (
            ("test", slice(None, boundary)),
            ("unseen", slice(boundary, None)),
        ):
            expected = np.asarray(truth)[selection]
            got = guess[selection]
            report.setdefault(name, {})[split] = metrics(expected, got)
    # Análise exploratória. A abstenção não é um acerto de classificação.
    unanimous = np.all(np.stack(list(predictions.values())) == "command", axis=0)
    report["consensus"] = {"methods": list(predictions)}
    for split, selection in (
        ("test", slice(None, boundary)),
        ("unseen", slice(boundary, None)),
    ):
        positive = np.asarray(truth)[selection] == "command"
        accepted = unanimous[selection]
        report["consensus"][split] = {
            "commands_found": int((accepted & positive).sum()),
            "commands_total": int(positive.sum()),
            "false_commands": int((accepted & ~positive).sum()),
            "abstained": int((~accepted).sum()),
        }
    predictions["consensus"] = np.where(unanimous, "command", "abstain")
    path = out / "speech.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    table = out / "speech.csv"
    with table.open("w", encoding="utf8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["split", "text", "expected", *predictions])
        writer.writerows(
            zip(
                ["test"] * boundary + ["unseen"] * (len(test) - boundary),
                test,
                truth,
                *predictions.values(),
            )
        )
    return [path, table]


def pilot_samples(data, pilot):
    seen = {
        example_key(text) for group in load_speech(data).values() for text, _ in group
    }
    items = []
    with pilot.open(encoding="utf-8") as file:
        for row in csv.DictReader(file, delimiter=";"):
            if row["split"] != "pilot" or not row["family"]:
                raise ValueError("Grupo de avaliação inválido.")
            for label in LABELS:
                phrase = row[label].strip()
                key = example_key(phrase)
                if not key or key in seen:
                    raise ValueError("Frase vazia ou repetida.")
                seen.add(key)
                items.append((phrase, label))
    return items
