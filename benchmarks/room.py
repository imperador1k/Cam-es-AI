"""Compara pedidos de sala com a operação e os argumentos exatos."""

import csv
import json
from collections import Counter
from pathlib import Path

from camoes.session import Session

ROOT = Path(__file__).resolve().parents[1]


def expected(row):
    action = row["action"]
    if action in ("rejected", "confirmation_required"):
        return {"status": action}
    args = {}
    if row["argument"]:
        key, value = row["argument"].split("=")
        args[key] = int(value) if key in ("delta", "percent", "players") else value
    return {"status": "simulated", "steps": [{"action": action, "args": args}]}


def evaluate():
    totals = Counter()
    misses = []
    with (ROOT / "datasets/room.csv").open(encoding="utf-8") as file:
        for row in csv.DictReader(file, delimiter=";"):
            session = Session()
            if row["context"]:
                session.request(row["context"])
            actual = session.request(row["text"])
            target = expected(row)
            if target["status"] == "confirmation_required":
                actual = (
                    {"status": actual["status"]} if not actual.get("steps") else actual
                )
            group = "negative" if target["status"] == "rejected" else "request"
            totals[group] += 1
            if actual == target:
                totals[group + "_correct"] += 1
            else:
                misses.append(row["text"])
    return {**totals, "misses": misses}


if __name__ == "__main__":
    print(json.dumps(evaluate(), ensure_ascii=False, indent=2))
