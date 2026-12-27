import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from camoes.reader import Reader, command, player
from scripts import piper_pt


class SpeechTests(unittest.TestCase):
    def test_profiles(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("camoes.reader.directory", return_value=Path(tmp)),
        ):
            with self.assertRaises(FileNotFoundError):
                command("normal")
            for name in ("venv/bin/piper", "pt.onnx", "pt.onnx.json"):
                path = Path(tmp) / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            self.assertIn("1.12", command("calma"))
            self.assertIn("1.0", command("normal"))
            self.assertIn("--output-raw", command("normal"))

    def test_bad_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pt.onnx"
            path.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                piper_pt.verify(path, piper_pt.FILES["onnx"])

    def test_players(self):
        with patch("camoes.reader.shutil.which", return_value=None):
            self.assertEqual(player()[0], "aplay")
        with patch("camoes.reader.shutil.which", return_value="paplay"):
            self.assertIn("--rate=22050", player())

    @patch("scripts.piper_pt.verify")
    @patch("scripts.piper_pt.command", return_value=["piper"])
    @patch("scripts.piper_pt.subprocess.run")
    def test_silent(self, run, argv, verify):
        run.return_value.stdout = b"\x00\x01" * 22050
        piper_pt.sample("normal")
        self.assertEqual(run.call_count, 1)
        self.assertEqual(verify.call_count, 2)
        run.return_value.stdout = b"\x00" * 44100
        with self.assertRaises(ValueError):
            piper_pt.sample("calma")

    @patch("camoes.reader.command", return_value=["piper"])
    @patch("camoes.reader.subprocess.Popen")
    def test_stop_both(self, popen, argv):
        from unittest.mock import MagicMock

        voice = MagicMock()
        output = MagicMock()
        popen.side_effect = [voice, output]
        voice.poll.return_value = output.poll.return_value = None
        reader = Reader("Música", "normal")
        self.assertIsNone(reader.poll())
        voice.stdin.write.assert_called_once_with("Música".encode())
        reader.stop()
        for proc in (voice, output):
            proc.kill.assert_called_once()
            proc.wait.assert_called_once()

    @unittest.skipUnless(os.getenv("DISPLAY"), "requer Xvfb")
    def test_stop_before_capture(self):
        import tkinter as tk

        from camoes.tv import Panel

        root = tk.Tk()
        self.addCleanup(root.destroy)
        with (
            patch("camoes.tv.Reader") as reader,
            patch("camoes.tv.Feedback"),
            patch("camoes.tv.threading.Thread") as thread,
        ):
            reader.return_value.poll.return_value = None
            panel = Panel(
                root, SimpleNamespace(windowed=True, speak=True, reader="calma")
            )
            self.addCleanup(panel.close)
            self.assertEqual(reader.call_args.args[1], "calma")
            events = Mock()
            events.attach_mock(reader.return_value.stop, "stop")
            events.attach_mock(thread.return_value.start, "start")
            panel.choose(0)
            self.assertEqual([x[0] for x in events.mock_calls], ["stop", "start"])
