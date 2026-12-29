import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/acer.sh"


class Shortcut(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        for name, body in {
            "sudo": 'printf "%s\\n" "$@"',
            "getent": 'echo "adega-kiosk:x:1000:1000::$HOME:/bin/bash"',
            "id": "echo 1000",
        }.items():
            path = self.home / name
            path.write_text("#!/bin/bash\n" + body + "\n")
            path.chmod(0o700)

    def invoke(self, action):
        return subprocess.run(
            ["bash", str(SCRIPT), action],
            env=dict(
                os.environ,
                HOME=str(self.home),
                PATH=str(self.home) + ":" + os.environ["PATH"],
            ),
            capture_output=True,
            text=True,
            check=False,
        )

    def test_existing(self):
        path = self.home / "camoes"
        path.write_text("personal")
        self.assertNotEqual(self.invoke("instalar").returncode, 0)
        self.assertEqual(path.read_text(), "personal")

    def test_install(self):
        self.assertEqual(self.invoke("instalar").returncode, 0)
        self.assertEqual((self.home / "camoes").read_bytes(), SCRIPT.read_bytes())
        self.assertEqual(self.invoke("instalar").returncode, 0)

    def test_separate_commands(self):
        self.assertIn("--status", self.invoke("estado").stdout)
        self.assertIn("--conversa", self.invoke("conversar").stdout)
        self.assertIn("--falar", self.invoke("falar").stdout)
        self.assertIn("--device\nacer", self.invoke("acer").stdout)
        self.assertIn("--voice-test", self.invoke("microfone").stdout)
        self.assertIn("--overlay", self.invoke("guia").stdout)
        for action in ("guia", "estado", "testar", "jogos", "ver"):
            self.assertNotIn("--voice-test", self.invoke(action).stdout)
        self.assertNotEqual(self.invoke("microfone extra").returncode, 0)

    def test_model_only(self):
        self.assertIn("--model-only", self.invoke("modelo").stdout)

    def test_chat_and_tv(self):
        self.assertIn("--chat", self.invoke("chat").stdout)
        self.assertIn("chat_model.py", self.invoke("inteligencia").stdout)
        rejected = self.invoke("tv")
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("não verificado", rejected.stderr)
        self.assertFalse(list(self.home.glob(".camoes-tv.*")))
