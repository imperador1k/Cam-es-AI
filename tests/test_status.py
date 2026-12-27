import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from camoes import status
from camoes.assistant import Assistant
from scripts.install import install


class LocalStatus(unittest.TestCase):
    def test_questions(self):
        for phrase, action in (
            ("Camões, qual é o volume atual?", "audio.level"),
            ("Qual é a música que está a tocar no Spotify?", "media.spotify"),
            ("Quanta bateria tenho?", "system.battery"),
            ("Qual é o uso do processador?", "system.cpu"),
        ):
            self.assertEqual(
                Assistant().request(phrase, voice=True)["steps"],
                [{"action": action, "args": {}}],
            )
        self.assertNotIn("steps", Assistant().request("não mostres a bateria"))
        self.assertEqual(
            len(Assistant().request("mostra a RAM e abre o Spotify")["steps"]), 2
        )

    @patch("camoes.status.read")
    def test_memory(self, read):
        read.return_value = "MemTotal: 4096 kB\nMemAvailable: 1024 kB"
        self.assertIn("1 MiB disponíveis de 4", status.memory())
        read.return_value = "MemTotal: 4096 kB"
        self.assertIn("indisponível", status.describe("system.ram"))

    @patch("camoes.status.time.sleep")
    @patch("camoes.status.ticks")
    def test_cpu(self, ticks, sleep):
        ticks.side_effect = [(100, 30), (200, 90), (1, 1), (1, 1)]
        self.assertIn("40%", status.cpu())
        self.assertIn("indisponível", status.describe("system.cpu"))

    def test_sensors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, text in (
                ("hwmon0/name", "coretemp"),
                ("hwmon0/temp1_input", "43000"),
                ("hwmon0/temp2_input", "52000"),
                ("hwmon1/name", "nvme"),
                ("hwmon1/temp1_input", "90000"),
                ("BAT0/capacity", "82"),
                ("BAT0/status", "Charging"),
            ):
                path = root / name
                path.parent.mkdir(exist_ok=True)
                path.write_text(text)
            with patch("camoes.status.Path", return_value=root):
                self.assertIn("52 °C", status.temperature())
                self.assertIn("82% · a carregar", status.battery())

    @patch("camoes.status.query")
    def test_volume(self, query):
        query.return_value = "Volume: 0.25 [MUTED]"
        self.assertIn("25% · em silêncio", status.volume())
        query.return_value = "invalid"
        self.assertIn("indisponível", status.describe("audio.level"))

    @patch("camoes.status.query")
    def test_spotify(self, query):
        query.side_effect = [
            '{"type":"s","data":"Paused"}',
            '{"type":"a{sv}","data":{"xesam:title":{"data":"Faixa\\nA"},"xesam:artist":{"data":["Artista"]}}}',
        ]
        self.assertEqual(status.spotify(), "Spotify · em pausa · Faixa A — Artista")
        for call in query.call_args_list:
            self.assertIn("--auto-start=no", call.args)
            self.assertIn("get-property", call.args)

    @patch("camoes.status.query")
    def test_no_title_over_ssh(self, query):
        query.return_value = '{"type":"s","data":"Playing"}'
        self.assertEqual(
            status.describe("media.spotify", details=False), "Spotify · a tocar"
        )
        query.assert_called_once()
        query.side_effect = ["", "app/com.spotify.Client/x86_64/stable"]
        self.assertIn("instalado", status.spotify())

    def test_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = install(Path(tmp))
            result = subprocess.run(
                [target, "--status"],
                env={"PATH": os.environ["PATH"], "HOME": tmp},
                text=True,
                capture_output=True,
                timeout=14,
                check=True,
            )
            self.assertIn("RAM", result.stdout)
            self.assertIn("Spotify", result.stdout)

    @unittest.skipUnless(os.getenv("DISPLAY"), "requer Xvfb")
    def test_panel(self):
        import tkinter as tk

        from camoes.tv import Panel

        root = tk.Tk()
        self.addCleanup(root.destroy)
        panel = Panel(root, SimpleNamespace(windowed=True, speak=False, shared=True))
        self.addCleanup(panel.close)
        with patch.object(panel, "read_status") as show:
            panel.send("Mostra a RAM")
            show.assert_not_called()
            panel.shared = False
            panel.send("Mostra a RAM e abre o Spotify")
            show.assert_not_called()
            panel.send("O que está a tocar no Spotify?", voice=True)
            show.assert_called_once_with("media.spotify")
        with patch("camoes.tv.status.describe", return_value="Bateria · 80%"):
            panel.send("Quanta bateria tenho?")
            root.after(300, root.quit)
            root.mainloop()
            self.assertEqual(panel.reply["message"], "Bateria · 80%")
            panel.send("Mostra a RAM")
            panel.send("Lista de comandos")
            root.after(300, root.quit)
            root.mainloop()
            self.assertEqual(panel.reply["status"], "help")
