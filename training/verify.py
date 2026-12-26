"""Verifica o manifesto e repete as previsões guardadas após reabrir o modelo."""

import csv
import hashlib
import json
import sys
from pathlib import Path

from predict import Classifier

folder = Path(sys.argv[1])
for name, digest in json.loads((folder / "manifest.json").read_text()).items():
    if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
        raise ValueError(name)
with (folder / "tfidf.csv").open(encoding="utf8") as file:
    rows = list(csv.DictReader(file))
predictions = Classifier(folder).predict([row["text"] for row in rows])
if list(predictions) != [row["prediction"] for row in rows]:
    raise ValueError("As previsões do modelo exportado divergem")
print(f"{len(rows)} previsões reproduzidas")
