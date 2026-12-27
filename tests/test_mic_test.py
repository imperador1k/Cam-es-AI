import subprocess
import unittest
from array import array
from types import SimpleNamespace
from unittest.mock import patch

from camoes.mic_test import capture, measure, source_status
from camoes.voice import FRAME, NoSpeech
from scripts.cinematic import trial


def frame(value):
    return array("h", [value, -value] * (FRAME // 4)).tobytes()


class MicTest(unittest.TestCase):
    def test_levels(self):
        with self.assertRaisesRegex(ValueError, "incompleta"):
            measure(b"")
        with self.assertRaisesRegex(NoSpeech, "digital"):
            measure(frame(0) * 3)
        with self.assertRaisesRegex(NoSpeech, "limiar"):
            measure(frame(150) * 5)
        with self.assertRaises(NoSpeech):
            measure(frame(1200) + frame(0) * 15)
        data = frame(150) * 5
        self.assertEqual(measure(data, 100), data)

    def test_complete_phrase_after_noise(self):
        audio = frame(1500) * 3 + frame(0) * 15 + frame(500) * 10
        self.assertEqual(measure(audio), audio)

    @patch("camoes.mic_test.subprocess.run")
    def test_capture_failures(self, run):
        run.return_value = SimpleNamespace(returncode=1, stderr=b"Device busy")
        with self.assertRaisesRegex(ValueError, "Device busy"):
            capture()
        run.side_effect = subprocess.TimeoutExpired("arecord", 10)
        with self.assertRaisesRegex(ValueError, "sem resposta"):
            capture()

    @patch("camoes.mic_test.subprocess.run")
    def test_monitor(self, run):
        run.side_effect = [
            SimpleNamespace(returncode=0, stdout=data)
            for data in (b"audio.monitor\n", b"Mute: yes\n")
        ]
        result = source_status()
        self.assertIn("monitor", result)
        self.assertIn("silenciada", result)

    @patch("scripts.install.verify")
    @patch("camoes.mic_test.source_status")
    @patch("scripts.cinematic.subprocess.run")
    @patch("camoes.mic_test.capture")
    @patch("pathlib.Path.is_file", return_value=True)
    @patch("scripts.cinematic.shutil.which", return_value="available")
    @patch("camoes.voice.transcribe")
    def test_sample_never_records_or_opens_tv(
        self, decode, which, exists, mic, run, source, verify
    ):
        decode.return_value = "lista de comandos."
        trial(sample=True)
        verify.assert_called_once()
        decode.return_value = "rádio, lista de comandos"
        with self.assertRaisesRegex(ValueError, "ajuda explícita"):
            trial(sample=True)
        mic.assert_not_called()
        run.assert_not_called()
