import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from camoes.hybrid import Hybrid
from camoes.library import Game
from scripts.tv_remote import manual_choice, steam_game


class GameLaunchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = patch.dict(os.environ, HOME=tmp.name, ADEGA_PS2_ROOT=tmp.name)
        home.start()
        self.addCleanup(home.stop)
        self.folder = Path(tmp.name) / ".local/share/Steam/steamapps"
        (self.folder / "common/Example").mkdir(parents=True)
        self.manifest(123)
        self.bot = Hybrid()
        self.ask = self.bot.request
        self.game = {"id": "steam_game", "appid": 123, "title": "Example"}

    def manifest(self, appid):
        (self.folder / f"appmanifest_{appid}.acf").write_text(
            f'"appid" "{appid}"\n"name" "Example"\n"StateFlags" "4"\n"installdir" "Example"\n'
        )

    def test_selected(self):
        self.ask("temos o Example?")
        self.assertEqual(self.ask("Camões, abre esse!", True)["suggestion"], self.game)
        self.assertEqual(self.ask("abre o lançador")["suggestion"], "steam")

    def test_recommendation(self):
        self.ask("sugere um jogo")
        self.ask("dá para dois?")
        self.assertEqual(self.ask("quero jogar esse")["suggestion"], self.game)

    def test_no_guess(self):
        self.assertNotIn("suggestion", self.ask("abre esse"))
        self.ask("mostra os jogos")
        self.assertNotIn("suggestion", self.ask("abre esse"))
        self.ask("o primeiro")
        self.bot.local.browse.until = 0
        self.assertNotIn("suggestion", self.ask("abre esse"))

    def test_conflicting_manifests(self):
        self.manifest(456)
        self.ask("temos o Example?")
        self.assertEqual(self.ask("abre esse")["suggestion"], "steam")

    def test_unsupported(self):
        for source in ["PS2", "Lutris", "RetroArch"]:
            with patch("camoes.library.scan", return_value=[Game(source, "Example")]):
                bot = Hybrid()
                bot.request("temos o Example?")
                result = bot.request("abre esse")
                if source == "PS2":
                    self.assertNotIn("suggestion", result)
                else:
                    self.assertEqual(result["suggestion"], source.lower())
                    self.assertIn("apenas", result["message"])

    def test_cancel_and_negative(self):
        self.ask("temos o Example?")
        for text in ["não abras esse", "abre esse e desliga", "abre esse; ls"]:
            self.assertNotIn("suggestion", self.ask(text))
        self.assertNotIn("suggestion", self.ask("abre esse"))

    def test_confirm(self):
        with patch("builtins.input", side_effect=["sim", "steam", "124", "123"]):
            for _ in range(3):
                self.assertIsNone(manual_choice(self.game))
            self.assertEqual(manual_choice(self.game), self.game)

    def test_reject(self):
        for bad in [True, 0, -1, 2**32, "123", "1; ls"]:
            self.assertFalse(steam_game(dict(self.game, appid=bad)))
        self.assertFalse(steam_game(dict(self.game, title="abc\n123")))
        self.assertFalse(steam_game(dict(self.game, argv=["steam"])))
