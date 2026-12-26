import os
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from camoes.adega import BUTTONS, Remote
from camoes.voice import NoSpeech
from camoes.wake import Detector, wait_for_call


class Wake(unittest.TestCase):
    def test_isolated(self):
        detector = Detector.__new__(Detector)
        detector.model = object()
        detector.recognizer = Mock()
        decoder = detector.recognizer.return_value
        for phrase in (
            "ó camões",
            "camões",
            "ajuda",
            "camões ajuda",
            "[unk] camões",
            "",
        ):
            decoder.FinalResult.return_value = '{"text":"' + phrase + '"}'
            self.assertEqual(detector.matches(b"pcm"), phrase in ("ó camões", "camões"))

    def test_retry(self):
        args = SimpleNamespace(device="default", threshold=250)
        detector = Mock()
        detector.matches.side_effect = [False, True]
        with patch(
            "camoes.wake.record", side_effect=[NoSpeech(), b"noise", b"wake"]
        ) as mic:
            self.assertTrue(wait_for_call(detector, args, threading.Event()))
            self.assertEqual(mic.call_count, 3)

    def test_cancel(self):
        stop = threading.Event()
        args = SimpleNamespace(device="default", threshold=250)
        detector = Mock()
        with patch("camoes.wake.record", side_effect=lambda *_: stop.set()):
            self.assertFalse(wait_for_call(detector, args, stop))
        detector.matches.assert_not_called()


class Controls(unittest.TestCase):
    def setUp(self):
        self.engine = Mock()
        self.remote = Remote(self.engine, lambda: ("sample", 7))

    def test_allowlist(self):
        with self.assertRaises(ValueError):
            self.remote.press("keyboard.text")
        self.engine.execute.assert_not_called()
        for button, (action, key, value) in BUTTONS.items():
            self.engine.execute.return_value = {
                "status": "accepted",
                "mode": "simulation",
                "executed": False,
                "generation": 7,
                "action": action,
            }
            self.assertIn("Simulação", self.remote.press(button))
            self.engine.execute.assert_called_with(
                "sample", {"generation": 7, "action": action, "args": {key: value}}
            )

    def test_generation(self):
        for gen in (True, 0, 2**63, "7"):
            Remote(self.engine, lambda gen=gen: ("sample", gen)).press("Volume + 3")
        self.engine.execute.assert_not_called()

    def test_dispatch(self):
        reply = {
            "status": "accepted",
            "mode": "linux-pilot",
            "action": "audio.volume",
            "executed": True,
            "generation": 7,
            "dispatch": "dispatched",
        }
        self.engine.execute.return_value = reply
        self.assertIn("enviado", self.remote.press("Volume + 3"))
        for changes in (
            {"generation": 6},
            {"dispatch": None},
            {"executed": False},
            {"action": "unknown"},
        ):
            self.engine.execute.return_value = reply | changes
            self.assertNotIn("enviado", self.remote.press("Volume + 3"))

    def test_error(self):
        self.engine.execute.side_effect = PermissionError("sample")
        self.assertNotIn("sample", self.remote.press("Volume + 3"))
        self.engine.execute.assert_called_once()

    @unittest.skipUnless(os.getenv("DISPLAY"), "requer Xvfb")
    def test_manual_only(self):
        import tkinter as tk

        from camoes.tv import Panel

        root = tk.Tk()
        self.addCleanup(root.destroy)
        panel = Panel(
            root, SimpleNamespace(windowed=True, speak=False), remote=self.remote
        )
        self.addCleanup(panel.close)
        panel.send("baixa o volume", voice=True)
        panel.send("ADEGA", voice=True)
        panel.choose(panel.actions.index("ADEGA"))
        panel.send("Volume + 3", voice=True)
        self.engine.execute.assert_not_called()
        panel.choose(panel.actions.index("ADEGA"))
        panel.choose(panel.actions.index("Volume + 3"))
        self.engine.execute.assert_called_once()

    def test_role_and_generation_bound(self):
        for role, held in (("GUEST", True), ("OWNER", False), ("ADMIN", 1)):
            self.engine.control.status.return_value = {
                "in_control": held,
                "controller": {"role": role, "generation": 2},
            }
            with self.assertRaises(PermissionError):
                Remote.bind(self.engine, "temporary")
        controller = {"role": "ADMIN", "generation": 2}
        self.engine.control.status.return_value = {
            "in_control": True,
            "controller": controller,
        }
        remote = Remote.bind(self.engine, "temporary")
        self.assertNotIn("temporary", repr(remote))
        controller["generation"] = 3
        self.assertNotIn("enviado", remote.press("Faixa anterior"))
        self.engine.execute.assert_not_called()

    @unittest.skipUnless(os.getenv("DISPLAY"), "requer Xvfb")
    def test_voice_only_offers_manual_controls(self):
        import tkinter as tk

        from camoes.tv import Panel

        root = tk.Tk()
        self.addCleanup(root.destroy)
        panel = Panel(
            root, SimpleNamespace(windowed=True, speak=False), remote=self.remote
        )
        self.addCleanup(panel.close)
        panel.send("baixa o som em oito pontos", voice=True)
        self.assertEqual(panel.reply["choices"], ["Volume − 3", "Volume + 3"])
        self.assertLess(panel.index, panel.offset)
        panel.send("sim", voice=True)
        panel.send("próxima música", voice=True)
        self.assertNotIn("Volume + 3", panel.actions)
        panel.control_until = 0
        panel.choose(panel.actions.index("Faixa seguinte"))
        self.assertNotIn("controls", panel.reply)
        for text in (
            "abre a Steam",
            "mete o volume a 99",
            "pausa a música",
            "abre o Kodi e baixa o volume",
        ):
            panel.send(text, voice=True)
            self.assertNotIn("controls", panel.reply)
        self.engine.execute.assert_not_called()
        panel.send("sobe o volume em seis pontos", voice=True)
        panel.choose(panel.actions.index("Volume + 3"))
        self.engine.execute.assert_called_once_with(
            "sample", {"generation": 7, "action": "audio.volume", "args": {"delta": 3}}
        )
