import unittest

from camoes import Session
from camoes.catalog import Action, valid
from camoes.language import NUMBERS


class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.ask = Session().request

    def test_composite(self):
        result = self.ask(
            "Ó Camões, abre o Spotify e depois baixa o volume em três pontos."
        )
        self.assertEqual(
            result,
            {
                "status": "simulated",
                "steps": [
                    {"action": "app.launch", "args": {"id": "spotify"}},
                    {"action": "audio.volume", "args": {"delta": -3}},
                ],
            },
        )

    def test_atomic_rejection(self):
        for text in [
            "mete o volume a -5%",
            "mete o volume a 101%",
            "mete o som a 1,5",
            "mete o som a 1.5",
            "baixa o som em 0",
            "sobe o volume em 11",
            "baixa o som em −3",
            "abre o terminal",
            "abre o Spotify",
            "apaga o disco",
            "baixa o som e pausa e retoma",
        ]:
            with self.subTest(text=text):
                self.assertEqual(
                    self.ask("abre o Spotify e " + text), {"status": "rejected"}
                )

    def test_all_percentages(self):
        for word, value in NUMBERS.items():
            reply = self.ask(f"mete o volume nos {word} por cento")
            self.assertEqual(reply["steps"][0]["args"], {"percent": value})

    def test_negation(self):
        for text in [
            "não abras o spotify",
            "se eu disser abre o terminal",
            "nunca inicies um jogo",
            "abre o spotify ou o kodi",
            "abre o spotify e não baixes o som",
            "abre o Spotify; pausa",
            "a" * 241,
        ]:
            self.assertEqual(self.ask(text), {"status": "rejected"})

    def test_ambiguity(self):
        self.assertEqual(
            self.ask("sai do silêncio")["steps"][0]["action"], "audio.unmute"
        )
        self.assertEqual(
            self.ask("põe isto sem som")["steps"][0]["action"], "audio.mute"
        )
        self.assertEqual(self.ask("se faz favor abre o Spotify")["status"], "simulated")
        self.assertEqual(
            self.ask("mostra-me os jogos para duas pessoas")["steps"][0]["args"],
            {"players": 2},
        )

    def test_context(self):
        self.ask("abre a Steam")
        self.assertEqual(
            Session().request("fecha isso"),
            {"status": "clarify", "question": "Que aplicação queres fechar?"},
        )
        self.assertEqual(
            self.ask("fecha isso"),
            {
                "status": "confirmation_required",
                "mentioned": "steam",
                "question": "Confirmas o fecho de steam?",
            },
        )
        self.assertEqual(
            self.ask("fecha isso"),
            {"status": "clarify", "question": "Que aplicação queres fechar?"},
        )

    def test_expiry(self):
        now = 0
        session = Session(clock=lambda: now)
        session.request("abre o kodi")
        now = 60
        self.assertEqual(
            session.request("fecha isso"),
            {"status": "clarify", "question": "Que aplicação queres fechar?"},
        )

    def test_cancel(self):
        self.ask("abre o kodi")
        self.assertEqual(self.ask("cancela"), {"status": "cancelled"})
        self.assertEqual(
            self.ask("fecha isso"),
            {"status": "clarify", "question": "Que aplicação queres fechar?"},
        )

    def test_restricted(self):
        self.assertEqual(
            self.ask("abre o terminal"), {"status": "maintenance_required"}
        )
        self.assertEqual(self.ask("fecha o Kodi")["status"], "confirmation_required")

    def test_contract(self):
        for step in (
            Action("shell"),
            Action("audio.set", {"percent": True}),
            Action("app.launch", {"id": "terminal"}),
            Action("audio.volume", {"delta": 4, "extra": True}),
        ):
            self.assertFalse(valid(step))
