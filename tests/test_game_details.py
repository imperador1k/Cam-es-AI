import unittest
from unittest.mock import patch

from camoes.assistant import Assistant
from camoes.conversation import Conversation
from camoes.hybrid import Hybrid
from camoes.library import Game


class GameDetailsTests(unittest.TestCase):
    def setUp(self):
        games = [
            Game("Steam", "Armagetron"),
            Game("Steam", "BombSquad", (1, 2, 3, 4)),
            Game("Steam", "BombSquad Deluxe"),
            Game("PS2", "Corrida", (2,)),
            Game("Steam", "Corrida", (1,)),
        ]
        scan = patch("camoes.library.scan", return_value=games)
        self.scan = scan.start()
        self.addCleanup(scan.stop)
        model = patch("camoes.chat.Chat.ask", side_effect=AssertionError)
        model.start()
        self.addCleanup(model.stop)
        self.bot = Hybrid()

    def ask(self, text):
        reply = self.bot.request(text, True)
        self.assertNotIn("suggestion", reply)
        self.assertNotIn("generated", reply)
        return reply["message"]

    def test_exact_name_beats_partial(self):
        self.assertIn(
            "BombSquad (Steam)", self.ask("Ó Camões, temos o jogo Bomb Squad?")
        )
        self.assertTrue(self.ask("Dá para dois?").startswith("Sim"))
        self.assertTrue(self.ask("Dá para jogar com cinco pessoas?").startswith("Não"))
        self.assertIn("1, 2, 3, 4", self.ask("Dá para quantos?"))
        self.scan.assert_called_once()

    def test_choose_platform(self):
        result = self.ask("Temos o Corrida?")
        self.assertIn("PS2", result)
        self.assertIn("Steam", result)
        self.assertIn("Escolhe", self.ask("Dá para dois?"))
        self.assertIn("Steam", self.ask("e o segundo?"))
        self.assertTrue(self.ask("Dá para dois?").startswith("Não"))
        self.assertIn("PS2", self.ask("1"))
        self.assertTrue(self.ask("Dá para dois?").startswith("Sim"))

    def test_relative_to_current_page(self):
        self.ask("mostra os jogos")
        self.assertIn("BombSquad", self.ask("o segundo"))
        self.ask("mais")
        self.assertIn("Escolhe", self.ask("dá para dois?"))
        self.assertIn("Corrida (Steam)", self.ask("o segundo"))
        self.assertIn("posição", self.ask("o terceiro"))
        self.assertIn("Escolhe", self.ask("quantos jogadores?"))

    def test_partial_and_unknown(self):
        self.assertIn("Deluxe", self.ask("procura na biblioteca bomb"))
        self.assertIn("Não tenho dados", self.ask("o segundo"))
        self.assertIn("Não tenho dados", self.ask("Dá para três?"))
        self.assertIn("Não encontrei", self.ask("temos o Inexistente?"))
        self.assertIn("Escolhe", self.ask("quantos jogadores?"))

    def test_filtered_page(self):
        self.ask("quantos jogos temos para dois?")
        self.ask("mostra a lista")
        self.assertIn("Corrida (PS2)", self.ask("o segundo"))
        self.assertIn("posição", self.ask("3"))

    def test_recommendation(self):
        with patch("camoes.recommend.choice", side_effect=lambda games: games[0]):
            self.assertIn("Armagetron", self.ask("sugere um jogo"))
            self.assertIn("Não tenho dados", self.ask("dá para dois?"))
            self.assertIn("BombSquad", self.ask("outro"))
            self.assertTrue(self.ask("dá para dois?").startswith("Sim"))

    def test_expiry(self):
        now = [0]
        chat = Conversation(Assistant(clock=lambda: now[0]))
        chat.request("temos o BombSquad?")
        now[0] = 60
        self.assertNotIn("BombSquad", chat.request("dá para dois?").get("message", ""))
        self.assertIsNone(chat.browse.focus)

    def test_compound_never_opens(self):
        self.assertIn("Não encontrei", self.ask("temos o BombSquad e abre a Steam?"))
