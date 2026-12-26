"""Mede a gramática local após aquecimento e regista as decisões por frase."""

import csv
import json
import statistics
import time
from pathlib import Path

from camoes import Session

root = Path(__file__).resolve().parents[1]
output = root / "artifacts"
output.mkdir(exist_ok=True)
with (root / "datasets/commands.csv").open(encoding="utf8") as file:
    rows = [row for row in csv.DictReader(file) if row["split"] == "regression"]
session = Session()
durations = []
for i in range(21):
    for row in rows:
        session = Session()
        start = time.perf_counter_ns()
        answer = session.request(row["text"])
        elapsed = time.perf_counter_ns() - start
        row["response"] = answer
        if i:
            durations.append(elapsed / 1e6)
quantiles = statistics.quantiles(durations, n=100, method="inclusive")
report = {
    "count": len(durations),
    "ms": {f"p{i}": quantiles[i - 1] for i in [50, 95, 99]},
    "decisions": rows,
}
(output / "simulation.json").write_text(
    json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8"
)
print(report["ms"])
