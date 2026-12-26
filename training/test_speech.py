import tempfile
import unittest
from collections import Counter
from pathlib import Path

from speech import LABELS, load_speech, pilot_samples


class SpeechTests(unittest.TestCase):
    def test_splits(self):
        rows = load_speech(Path(__file__).resolve().parents[1] / "datasets/speech.csv")
        for split, size in [("train", 66), ("test", 12), ("unseen", 12)]:
            self.assertEqual(
                Counter(label for _, label in rows[split]),
                {label: size for label in LABELS},
            )

    def test_bad_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "cases.csv"
            for bad in ["test;apps;x;y;z;t", "test;other;Abre;y;z;t"]:
                path.write_text(
                    "split;family;command;question;conversation;negation\ntrain;apps;abre;a;b;c\n"
                    + bad
                    + "\n"
                )
                with self.assertRaises(ValueError):
                    load_speech(path)

    def test_unseen_families_and_repetitions(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "cases.csv"
            for bad in ("unseen;apps;x;y;z;t", "unseen;other;Ó CAMÕES!;y;z;t"):
                path.write_text(
                    "split;family;command;question;conversation;negation\ntrain;apps;o camoes;a;b;c\n"
                    + bad
                    + "\n"
                )
                with self.assertRaises(ValueError):
                    load_speech(path)

    def test_pilot(self):
        data = Path(__file__).resolve().parents[1] / "datasets/speech.csv"
        rows = pilot_samples(data, data.with_name("pilot.csv"))
        self.assertEqual(
            Counter(label for _, label in rows), {label: 8 for label in LABELS}
        )
        with tempfile.TemporaryDirectory() as folder:
            pilot = Path(folder) / "pilot.csv"
            pilot.write_text(
                "split;family;command;question;conversation;negation\npilot;group;Inicia o Kodi!;a;b;c\n"
            )
            with self.assertRaises(ValueError):
                pilot_samples(data, pilot)
