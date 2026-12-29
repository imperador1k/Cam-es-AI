import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from camoes.room_test import PHRASES, RoomTest
from scripts.install import install


class Install(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def test_roundtrip(self):
        target = install(self.home)
        install(self.home)
        result = subprocess.run(
            [target, "--help"],
            cwd=self.home,
            env={"HOME": str(self.home), "PATH": os.environ["PATH"]},
            capture_output=True,
            check=True,
        )
        self.assertIn(b"--shared", result.stdout)
        install(self.home, remove=True)
        self.assertFalse(target.exists())

    def test_unknown_program(self):
        target = install(self.home)
        target.write_text("custom")
        for remove in (True, False):
            with self.assertRaises(ValueError):
                install(self.home, remove=remove)
        self.assertEqual(target.read_text(), "custom")

    def test_model_integrity(self):
        source = self.home / "wrong.bin"
        source.write_bytes(b"other")
        with self.assertRaises(ValueError):
            install(self.home, source=source)
        self.assertFalse((self.home / ".local/bin/camoes-sala").exists())

    def test_assessment(self):
        trial = RoomTest()
        trial.score("lista de coisas", 1)
        for phrase in PHRASES[1:]:
            reply = trial.score(phrase, 2)
        self.assertIn("4/5", reply["message"])
        self.assertIn("2.0 s", reply["message"])

    @unittest.skipUnless(os.getenv("DISPLAY"), "requer Xvfb")
    def test_shared(self):
        import tkinter as tk

        from camoes.tv import Panel

        root = tk.Tk()
        self.addCleanup(root.destroy)
        with patch("camoes.tv.Feedback") as store, patch("camoes.tv.listen") as mic:
            panel = Panel(
                root, SimpleNamespace(windowed=True, speak=False, shared=True)
            )
            self.addCleanup(panel.close)
            self.assertIn("setas", panel.answer.cget("text"))
            panel.choose(0)
            panel.send("rever correções")
            panel.send("comandos de preferências")
            self.assertNotIn("Pessoal", panel.pages)
            self.assertNotIn("Testar voz", panel.actions)
            self.assertNotIn("Falar", panel.actions)
            store.assert_not_called()
            mic.assert_not_called()
