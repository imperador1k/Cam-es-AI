"""Verificações rápidas para o laboratório, sem pesos nem GPU."""

import tempfile
import unittest
from pathlib import Path

import numpy as np
from selective import counts, evaluate, extend
from train import load, normalize


class SelectionTests(unittest.TestCase):
    def test_partition(self):
        self.assertEqual(
            {k: len(v) for k, v in load().items()},
            {
                "train": 1406,
                "validation": 80,
                "regression": 80,
                "probe": 45,
                "calibration": 40,
                "holdout": 65,
                "challenge": 40,
            },
        )

    def test_reject_leakage(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.csv"
            for bad in [
                "holdout,a,ip,Outro exemplo",
                "holdout,b,ip,OLÁ!",
                "holdout,b,outro,Exemplo",
            ]:
                path.write_text(
                    "split,family,label,text\ncalibration,a,ip,Teste\n"
                    + bad
                    + "\ncalibration,a,ignorar,Dados\nholdout,b,ignorar,Nada\nholdout,b,ip,Mais um\n"
                )
                with self.assertRaises(ValueError):
                    extend(
                        {"train": [("Ola", "ip"), ("Nao", "ignorar")]}, normalize, path
                    )

    def test_holdout_cannot_change_threshold(self):
        groups = {
            "calibration": [("a", "ip"), ("b", "ignorar")],
            "holdout": [("c", "ip")],
        }
        with tempfile.TemporaryDirectory() as folder:
            for score in [0.0, 1.0]:
                report = evaluate(
                    groups,
                    np.array(["ip", "ip", "ip"]),
                    np.array([0.85, 0.3, score]),
                    Path(folder) / "report.csv",
                )
                self.assertEqual(report["threshold"], 0.31)
                self.assertEqual(
                    report["holdout"]["selected"]["correct_positive"], int(score)
                )

    def test_distinguish_error_types(self):
        result = counts(
            np.array(["ip", "ip", "ip", "ignorar"]),
            np.array(["ip", "ram", "ignorar", "ram"]),
        )
        for key in [
            "correct_positive",
            "wrong_positive",
            "rejected_positive",
            "false_positive",
        ]:
            self.assertEqual(result[key], 1)
