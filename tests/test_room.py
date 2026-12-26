import io
import os
import tempfile
import unittest
import wave
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from camoes.assistant import Assistant
from camoes.feedback_cli import manage
from camoes.guide import PAGES
from camoes.learning import Feedback
from camoes.voice import FRAME, read_wav, speech, transcribe


class Room(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Feedback(Path(tmp.name) / "room.sqlite3")
        self.addCleanup(self.store.close)
        self.now = 0
        self.bot = Assistant(self.store, clock=lambda: self.now)
        self.ask = self.bot.request

    def test_spoken_help(self):
        for phrase in (
            "Camões da me a lista de comandos",
            "Ó Camões, dá-me a lista de comandos!",
            "Ajuda",
            "O que sabes fazer?",
            "mostra-me os comandos disponíveis",
        ):
            self.assertEqual(self.ask(phrase, voice=True)["page"], "Início")
        self.assertEqual(
            self.ask("opção dois", voice=True)["steps"][0]["action"], "audio.volume"
        )
        self.assertEqual(self.ask("dois")["status"], "help")
        self.assertFalse(self.store.path.exists())

    def test_topics(self):
        self.assertEqual(self.ask("comandos de música")["page"], "Música")
        self.assertEqual(self.ask("volume estranho da sala")["page"], "Som")
        self.assertEqual(self.ask("não abras os jogos")["page"], "Jogos")
        self.assertEqual(self.store.rows(), [])
        for page, options in PAGES.items():
            if page != "Pessoal":
                for option in options:
                    self.bot.reset()
                    self.assertIn(
                        self.ask(option)["status"],
                        ["simulated", "clarify", "confirmation_required"],
                        option,
                    )

    def test_help_cancels(self):
        self.ask("fecha o Kodi")
        self.ask("ajuda")
        self.assertNotIn("steps", self.ask("sim"))
        self.now = 61
        self.assertNotIn("steps", self.ask("opção um"))

    def test_review(self):
        self.ask("liga a minha banda")
        self.ask("corrige", voice=True)
        self.ask("opção um", voice=True)
        self.ask("guardar correção", voice=True)
        self.assertFalse(self.store.path.exists())
        self.ask("guardar correção")
        self.ask("aprovar para treino", voice=True)
        self.assertEqual(self.store.rows()[0].state, "pending")
        self.ask("aprovar para treino")
        self.ask("treinar sugestões")
        self.ask("ativar sugestões", voice=True)
        self.assertFalse(self.store.rows()[0].active)
        self.ask("ativar sugestões")
        self.assertEqual(self.ask("liga a minha banda")["choices"], ["Sim", "Cancelar"])
        self.assertEqual(self.ask("sim")["steps"][0]["args"]["id"], "spotify")
        out = io.StringIO()
        with patch("builtins.input", return_value="sim"), redirect_stdout(out):
            manage(self.store, "/exportar", None)
        self.assertEqual(out.getvalue().strip(), '{"open_app": 1}')

    def test_usual(self):
        for text in (
            "Define o habitual",
            "Spotify",
            "trinta e cinco por cento",
            "Guardar preferência",
        ):
            self.ask(text, voice=True)
        self.assertIsNone(self.store.favourite())
        self.ask("Guardar preferência")
        self.store.close()
        self.ask("Ó Camões mete o habitual")
        plan = self.ask("Sim, mas hoje mete nos 20%")
        self.assertEqual(plan["steps"][1]["args"]["percent"], 20)
        self.ask("mete o habitual")
        self.assertEqual(self.ask("sim")["steps"][1]["args"]["percent"], 35)
        self.ask("mete o habitual")
        self.assertNotIn("steps", self.ask("sim mas hoje mete nos 101%"))
        self.store.clear()
        self.assertIsNone(self.store.favourite())

    def test_expiry(self):
        for text in ("define o habitual", "rádio", "50%"):
            self.ask(text)
        self.now = 61
        self.ask("guardar preferência")
        self.assertIsNone(self.store.favourite())

    @unittest.skipUnless(os.getenv("DISPLAY"), "requer sessão gráfica ou Xvfb")
    def test_remote(self):
        import tkinter as tk

        from camoes.tv import Panel

        root = tk.Tk()
        self.addCleanup(root.destroy)
        with patch("camoes.tv.Feedback", return_value=self.store):
            panel = Panel(root, SimpleNamespace(windowed=True, speak=False))
        self.addCleanup(panel.close)
        root.update()
        panel.entry.focus_force()

        def press(key):
            root.event_generate("<" + key + ">")
            root.update()

        press("Right")
        self.assertEqual(panel.bot.page, "Som")
        panel.entry.insert(0, "camões dá-me a lista de comandos")
        press("Return")
        press("Down")
        press("Return")
        self.assertEqual(panel.reply["steps"][0]["action"], "audio.volume")
        press("Escape")
        self.assertEqual(panel.reply["page"], "Início")


class Audio(unittest.TestCase):
    def test_silence(self):
        quiet = bytes(FRAME)
        sound = b"\x00\x10" * (FRAME // 2)
        with self.assertRaises(ValueError):
            speech([quiet, sound] + [quiet] * 15)
        self.assertEqual(len(speech([sound] * 3 + [quiet] * 20)), 13 * FRAME)

    def test_wav(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.wav"
            for rate in (8000, 16000):
                with wave.open(str(path), "wb") as w:
                    w.setparams((1, 2, rate, 0, "NONE", ""))
                    w.writeframes(b"\x00\x10" * FRAME)
                if rate == 8000:
                    with self.assertRaises(ValueError):
                        read_wav(path, 250)
                else:
                    self.assertEqual(len(read_wav(path, 250)), FRAME * 2)

    @unittest.skipUnless(hasattr(os, "memfd_create"), "Linux")
    def test_whisper(self):
        def fake(cmd, **kwargs):
            self.assertEqual(cmd[-1], "/dev/stdin")
            self.assertEqual(kwargs["stdin"].read(4), b"RIFF")
            return SimpleNamespace(stdout=b" Ajuda.\n")

        with patch("subprocess.run", side_effect=fake):
            self.assertEqual(transcribe(bytes(FRAME), "model"), "Ajuda.")
