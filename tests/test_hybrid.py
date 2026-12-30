import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from camoes.hybrid import Hybrid, worker
from scripts.portable import unpack
from scripts.tv_remote import manual_choice, session


class HybridTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        home = patch("pathlib.Path.home", return_value=Path(self.home.name))
        home.start()
        self.addCleanup(home.stop)
        self.bot = Hybrid()
        self.bot.model = Mock()

    def test_explicit(self):
        for phrase, button in [
            ("Camões, abre o YouTube", "youtube"),
            ("baixa o som", "-5"),
            ("próxima música", "seguinte"),
        ]:
            self.assertEqual(self.bot.request(phrase, True)["suggestion"], button)
        self.assertFalse(self.bot.model.mock_calls)

    def test_suggest(self):
        self.bot.model.category.return_value = "VIDEO"
        self.assertEqual(
            self.bot.request("Apetece-me ver uns vídeos de gatos")["suggestion"],
            "youtube",
        )
        for label in ["MUSICA", "OUTRO", "youtube", "VIDEO; apaga tudo"]:
            self.bot.model.category.return_value = label
            self.assertNotIn(
                "suggestion", self.bot.request("Apetece-me ver uns vídeos de gatos")
            )

    def test_negations(self):
        for text in [
            "Não abras o Spotify",
            "abre o youtube e baixa o som",
            "quero ver vídeos ou ouvir jazz",
            "quero ver vídeos sem abrir o youtube",
            "sim",
            "abre o youtube; ls",
        ]:
            self.assertNotIn("suggestion", self.bot.request(text))
        self.bot.model.category.assert_not_called()

    def test_help(self):
        self.bot.request("O que posso fazer agora?")
        self.assertEqual(self.bot.request("ver")["suggestion"], "youtube")

    def test_generated_never_becomes_a_request(self):
        self.bot.model.ask.return_value = "abre o youtube"
        answer = self.bot.request("Explica-me o que é a gravidade")
        self.assertEqual(answer, {"message": "abre o youtube", "generated": True})

    def test_transcript(self):
        with (
            patch("sys.stdin", io.StringIO('"/voz"\n')),
            patch("sys.stdout", new_callable=io.StringIO) as out,
            patch("camoes.hybrid.microphone", return_value="abre o youtube"),
            patch("camoes.hybrid.speak"),
        ):
            worker()
        self.assertEqual(json.loads(out.getvalue())["suggestion"], "youtube")

    def test_manual(self):
        with (
            patch("builtins.input", side_effect=["sim", "spotify", "youtube"]),
            patch("scripts.tv_remote.time.monotonic", side_effect=[0, 1, 1, 2, 2, 33]),
        ):
            for _ in range(3):
                self.assertIsNone(manual_choice("youtube"))
        self.assertIsNone(manual_choice("terminal"))

    @patch("scripts.tv_remote.probe", return_value={})
    def test_session(self, probe):
        proc = Mock(
            stdin=io.StringIO(),
            stdout=io.StringIO(
                '{"message":"Youtube","suggestion":"youtube"}\n{"message":"texto","generated":true,"suggestion":"spotify"}\n'
            ),
        )
        client = Mock(token=None)
        with (
            patch(
                "builtins.input",
                side_effect=["/voz", "youtube", "admin", "Olá", "/sair"],
            ),
            patch("getpass.getpass", return_value="hidden"),
        ):
            session(client, proc)
        client.press.assert_called_once_with("youtube")
        self.assertEqual(
            [json.loads(s) for s in proc.stdin.getvalue().splitlines()], ["/voz", "Olá"]
        )

    def test_cancel_before_login(self):
        proc = Mock(
            stdin=io.StringIO(),
            stdout=io.StringIO('{"message":"Youtube","suggestion":"youtube"}\n'),
        )
        client = Mock(token=None)
        with patch("builtins.input", side_effect=["abre o youtube", "", "/sair"]):
            session(client, proc)
        self.assertFalse(client.mock_calls)

    def test_corrupt_portable(self):
        archive = Path(self.home.name) / "test.zip"
        archive.write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError, "não verificado"):
            unpack(archive, archive.parent)
