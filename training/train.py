"""Comparação reprodutível de representações para as 36 etiquetas históricas."""

import argparse
import csv
import hashlib
import json
import re
import time
import unicodedata
import zipfile
from pathlib import Path

import numpy as np
import sklearn
from selective import evaluate, extend
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import FeatureUnion

ROOT = Path(__file__).resolve().parents[1]


def normalize(text):
    text = unicodedata.normalize("NFD", text.casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\b\d+\b", "numero", " ".join(re.findall("[a-z0-9]+", text)))


def load():
    groups = {key: [] for key in ("train", "validation", "regression", "probe")}
    seen = {}
    for name in ("commands", "probes"):
        with (ROOT / f"datasets/{name}.csv").open(encoding="utf8") as file:
            for row in csv.DictReader(file):
                text, label, split = row["text"], row["label"], row["split"]
                key = normalize(text)
                if not key or not label or key in seen:
                    raise ValueError((row, seen.get(key)))
                seen[key] = (split, label)
                groups[split].append((text, label))
    classes = {y for _, y in groups["train"]}
    if len(classes) != 36 or any(
        {y for _, y in group} != classes for group in groups.values()
    ):
        raise ValueError("Cobertura de etiquetas inválida")
    extend(groups, normalize, ROOT / "datasets/contrast.csv")
    return groups


def run(out, encoder):
    groups = load()
    out.mkdir(exist_ok=True, parents=True)
    texts, labels = zip(*(row for group in groups.values() for row in group))
    n = len(groups["train"])
    features = FeatureUnion(
        [
            ("word", TfidfVectorizer(ngram_range=(1, 2))),
            ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))),
        ]
    )
    clean = list(map(normalize, texts))
    features.fit(clean[:n])
    files = []
    report = {
        "sklearn": sklearn.__version__,
        "numpy": np.__version__,
        "seed": 77,
        "sizes": {s: len(g) for s, g in groups.items()},
        "data": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (ROOT / "datasets").glob("*.csv")
        },
    }
    for name in ["tfidf", "minilm"] if encoder else ["tfidf"]:
        start = time.perf_counter()
        if name == "minilm":
            from encoder import embed

            x = embed(clean, encoder)
        else:
            x = features.transform(clean)
        clf = LogisticRegression(
            C=10, class_weight="balanced", random_state=77, max_iter=500
        ).fit(x[:n], labels[:n])
        pred = clf.predict(x)
        path = out / f"{name}.npz"
        np.savez_compressed(
            path, weights=clf.coef_, bias=clf.intercept_, classes=clf.classes_
        )
        files.append(path)
        with np.load(path, allow_pickle=False) as model:
            restored = model["classes"][
                (x @ model["weights"].T + model["bias"]).argmax(axis=1)
            ]
            if not np.array_equal(restored, pred):
                raise ValueError("Divergência após exportação")
        if name == "tfidf":
            path = out / "features.json"
            path.write_text(
                json.dumps(
                    {
                        key: {
                            "terms": vec.get_feature_names_out().tolist(),
                            "idf": vec.idf_.tolist(),
                        }
                        for key, vec in features.transformer_list
                    }
                )
            )
            files.append(path)
        metrics = report[name] = {"seconds": round(time.perf_counter() - start, 3)}
        selection = out / f"{name}_selection.csv"
        metrics["selection"] = evaluate(
            groups, pred, clf.predict_proba(x).max(axis=1), selection
        )
        files.append(selection)
        offset = 0
        path = out / f"{name}.csv"
        files.append(path)
        with path.open("w", encoding="utf8", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(["split", "text", "expected", "prediction"])
            for split, group in groups.items():
                end = offset + len(group)
                actual = np.array(labels[offset:end])
                guess = pred[offset:end]
                if split != "train":
                    metrics[split] = {
                        "correct": int((actual == guess).sum()),
                        "accuracy": float(accuracy_score(actual, guess)),
                        "macro_f1": float(
                            f1_score(actual, guess, average="macro", zero_division=0)
                        ),
                        "false_positive": int(
                            ((actual == "ignorar") & (guess != "ignorar")).sum()
                        ),
                    }
                    writer.writerows(
                        (split, s, k, a) for (s, k), a in zip(group, guess)
                    )
                offset = end
    path = out / "metrics.json"
    path.write_text(json.dumps(report, indent=2))
    files.append(path)
    from speech import compare

    files.extend(compare(ROOT, out, encoder))
    package(out, files)
    print(json.dumps(report, indent=2))


def package(out, files):
    manifest = out / "manifest.json"
    manifest.write_text(
        json.dumps(
            {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
            indent=2,
        )
    )
    with zipfile.ZipFile(out / "results.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for path in [*files, manifest]:
            archive.write(path, path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--encoder", type=Path, help="Ativa o MiniLM e usa esta pasta de cache"
    )
    parser.add_argument("--out", type=Path, default=ROOT / "artifacts")
    args = parser.parse_args()
    run(args.out, args.encoder)
