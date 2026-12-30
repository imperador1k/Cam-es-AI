import unittest
from unittest.mock import patch

from camoes.assistant import Assistant
from camoes.conversation import Conversation
from camoes.hybrid import Hybrid
from camoes.library import Game


class GameDialogueTests(unittest.TestCase):
    def setUp(self):
        games = [
            Game("Steam", f"Jogo {n}", (2,) if n <= 5 else ()) for n in range(1, 21)
        ]
        games[-1] = Game("PS2", "Último", (1,))
        scan = patch("camoes.library.scan", return_value=games)
        self.scan = scan.start()
        self.addCleanup(scan.stop)
        self.bot = Hybrid()
        self.ask = self.bot.request

    @patch("camoes.chat.Chat.ask", side_effect=AssertionError)
    @patch("camoes.chat.Chat.category", side_effect=AssertionError)
    def test_acer_transcript(self, category, ask):
        for phrase, expected in [
            ("apetece-me fazer algo engraçado o que tens ?", "Sugiro"),
            ("quero jogar", "Mostra os jogos"),
            ("1", "1–3 de 20"),
            ("mais", "4–6 de 20"),
            ("quantos jogos temos disponiveis?", "20 jogos"),
            ("Camões, mostra mais!", "7–9 de 20"),
            ("anteriores", "4–6 de 20"),
        ]:
            reply = self.ask(phrase)
            self.assertIn(expected, reply["message"])
            self.assertNotIn("suggestion", reply)
        self.assertEqual(self.scan.call_count, 2)

    def test_direct_and_positions(self):
        reply = self.ask("Quantos jogos disponíveis temos?")
        self.assertIn("Steam 19", reply["message"])
        self.assertIn("PS2 1", reply["message"])
        self.assertIn("1–3", self.ask("quais são?")["message"])
        self.assertIn("primeira página", self.ask("volta")["message"])
        self.assertIn("19–20", self.ask("última página")["message"])
        self.assertIn("última página", self.ask("mais")["message"])
        self.assertIn("16–18", self.ask("página anterior", True)["message"])
        self.scan.assert_called_once()

    def test_players(self):
        self.assertIn("5 jogos", self.ask("quantos jogos temos para dois?")["message"])
        self.assertIn("14", self.ask("quantos são?")["message"])
        self.assertIn("4–5", self.ask("mais jogos")["message"])
        self.assertIn("20 jogos", self.ask("quantos jogos no total?")["message"])
        self.assertIn("1–3 de 20", self.ask("mostra")["message"])
        self.assertIn("Último", self.ask("e para um?")["message"])

    def test_empty(self):
        self.scan.return_value = []
        for text in ("Quantos jogos temos?", "mais", "anteriores"):
            self.assertIn("Não encontrei", self.ask(text)["message"])

    def test_no_game_suggestion_after_decline(self):
        self.ask("Não quero jogar")
        self.assertIn("história", self.ask("Vamos fazer algo divertido?")["message"])
        self.scan.assert_not_called()

    def test_expiry_and_interruption(self):
        now = [0]
        chat = Conversation(Assistant(clock=lambda: now[0]))
        chat.request("mostra os jogos")
        now[0] = 60
        self.assertNotIn("library", chat.request("mais"))
        chat.request("mostra os jogos")
        chat.request("cancelar")
        self.assertNotIn("library", chat.request("mais"))

    def test_no_partial_matches(self):
        chat = Conversation(Assistant())
        for text in (
            "quantos jogos temos e abre a Steam",
            "não quero fazer algo divertido",
            "quantos jogos temos para 17",
        ):
            self.assertNotIn("steps", chat.request(text))
        self.scan.assert_not_called()
