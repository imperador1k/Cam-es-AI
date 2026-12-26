"""Protege as intenções reconhecidas no conjunto histórico sem contabilizar execução."""

import csv
import unittest
from pathlib import Path

from camoes import Session

LABELS = {
    "audio.set": "fixar",
    "audio.mute": "mudo",
    "audio.unmute": "repor",
    "audio.toggle": "alternar",
    "system.disk": "disco",
    "system.ip": "ip",
    "system.temperature": "temperatura",
    "system.ram": "ram",
    "app.home": "home",
    "window.maximize": "maximizar",
    "window.minimize": "minimizar",
    "media.pause": "pausa",
    "media.resume": "retomar",
    "games.list": "jogos",
    "app.close": "fechar",
}


def legacy_label(step):
    action = step["action"]
    if action == "app.launch":
        return step["args"]["id"]
    if action == "media.transport":
        return step["args"]["operation"].replace("_", "")
    if action == "audio.volume":
        return "subir" if step["args"]["delta"] > 0 else "baixar"
    return LABELS[action]


class RegressionTests(unittest.TestCase):
    def test_historical_commands(self):
        path = Path(__file__).resolve().parents[1] / "datasets/commands.csv"
        with path.open(encoding="utf8") as file:
            rows = [row for row in csv.DictReader(file) if row["split"] == "regression"]
        self.assertEqual(len(rows), 80)
        covered = 0
        for row in rows:
            with self.subTest(text=row["text"]):
                response = Session().request(row["text"])
                if row["label"] == "ignorar":
                    self.assertEqual(response, {"status": "rejected"})
                elif response["status"] == "simulated":
                    self.assertEqual(len(response["steps"]), 1)
                    self.assertEqual(legacy_label(response["steps"][0]), row["label"])
                    covered += 1
        self.assertGreaterEqual(covered, 41)
