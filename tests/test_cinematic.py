import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import cinematic


class Cinematic(unittest.TestCase):
    def test_compare(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(
                cinematic,
                "REFERENCE",
                {"launcher.py": hashlib.sha256(b"sample").hexdigest()},
            ),
        ):
            root = Path(tmp)
            self.assertFalse(cinematic.compare(root))
            launcher = root / "launcher.py"
            launcher.write_bytes(b"sample")
            self.assertTrue(cinematic.compare(root))
            launcher.write_bytes(b"changed")
            self.assertFalse(cinematic.compare(root))

    def test_card_requires_matching_icon(self):
        def digest(data):
            return hashlib.sha256(data).hexdigest()

        catalog = cinematic.CATALOG
        card = {catalog: digest(b"new"), "icon.svg": digest(b"icon")}
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(cinematic, "REFERENCE", {catalog: digest(b"old")}),
            patch.object(cinematic, "CARD", card),
        ):
            root = Path(tmp)
            (root / catalog).parent.mkdir()
            (root / catalog).write_bytes(b"old")
            self.assertTrue(cinematic.compare(root))
            (root / catalog).write_bytes(b"new")
            self.assertFalse(cinematic.compare(root))
            (root / "icon.svg").write_bytes(b"icon")
            self.assertTrue(cinematic.compare(root))
            (root / "icon.svg").write_bytes(b"changed")
            self.assertFalse(cinematic.compare(root))

    @patch("camoes.mic_test.source_status", return_value="entrada de teste")
    @patch("scripts.cinematic.subprocess.run")
    @patch("scripts.cinematic.shutil.which", return_value="available")
    @patch("pathlib.Path.is_file", return_value=True)
    @patch("camoes.mic_test.capture", return_value=b"pcm")
    @patch("camoes.voice.transcribe")
    def test_help_only(self, transcribe, record, exists, which, run, source):
        transcribe.return_value = "Camões, abre o Spotify"
        cinematic.trial()
        run.assert_not_called()
        transcribe.return_value = "Camões, dá-me a lista de comandos"
        cinematic.trial()
        run.assert_called_once_with(
            [Path.home() / ".local/bin/camoes-sala", "--overlay"],
            check=True,
            timeout=16,
        )
