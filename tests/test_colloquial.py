import unittest

from benchmarks.room import evaluate
from camoes.assistant import Assistant
from camoes.session import Session


class Colloquial(unittest.TestCase):
    def test_examples(self):
        results = evaluate()
        self.assertEqual(results["misses"], [])
        self.assertEqual((results["request"], results["negative"]), (44, 30))

    def test_topic_timeout(self):
        now = 0
        bot = Assistant(clock=lambda: now)
        bot.request("somos oito, o que podemos jogar?")
        now = 59
        self.assertEqual(
            bot.request("E para dois?", voice=True)["steps"][0]["args"], {"players": 2}
        )
        now = 119
        self.assertNotIn("steps", bot.request("e para cinco"))

    def test_replacements(self):
        ask = Session().request
        ask("mete o volume nos trinta e dois")
        for reply, expected in [
            ("Afinal, põe nos trinta e um", {"percent": 31}),
            ("Baixa mais dois", {"delta": -2}),
            ("Sobe mais quatro pontos", {"delta": 4}),
            ("antes a metade", {"percent": 50}),
        ]:
            self.assertEqual(ask(reply)["steps"][0]["args"], expected)

    def test_interruption(self):
        for phrase in (
            "cancela",
            "abre o Kodi",
            "não aumentes",
            "qual é o IP local",
            "não percebi",
            "",
        ):
            ask = Session().request
            ask("baixa aí o som")
            ask(phrase)
            self.assertEqual(ask("mais um bocadinho")["status"], "rejected")

    def test_invalid_follow_up(self):
        for phrase in (
            "menos -2",
            "mais 11",
            "mais 2,5",
            "baixa mais zero",
            "afinal nos 30%%",
            "afinal a 101",
            "afinal nos 20 e abre a Steam",
            "se puderes aumenta mais 3 e fecha tudo",
        ):
            ask = Session().request
            ask("baixa aí o som")
            self.assertEqual(ask(phrase), {"status": "rejected"}, phrase)
            self.assertEqual(ask("mais dois"), {"status": "rejected"})

    def test_partial(self):
        for text in (
            "mete o som a 35%%",
            "põe o volume a metade por cento",
            "somos oito ou nove mostra os jogos disponíveis",
            "abre a aplicação do Kodi e não mexas no som",
            "o Pedro disse leva-me ao menu",
            "põe a rádio a funcionar amanhã",
        ):
            self.assertEqual(Session().request(text), {"status": "rejected"}, text)

    def test_accent_and_conjunction(self):
        for phrase, action in [
            ("Qual é o IP local?", "system.ip"),
            ("Que jogos é que tenho instalados?", "games.list"),
            ("Põe a música em pausa", "media.pause"),
            ("Alterna entre tocar e pausar", "media.transport"),
        ]:
            self.assertEqual(Session().request(phrase)["steps"][0]["action"], action)
        self.assertEqual(
            Session().request("abre a rádio e põe a música em pausa")["steps"],
            [
                {"action": "app.launch", "args": {"id": "radio"}},
                {"action": "media.pause", "args": {}},
            ],
        )

    def test_inexact_level(self):
        bot = Assistant()
        reply = bot.request("Põe o volume nos vinte e tal", voice=True)
        self.assertNotIn("steps", reply)
        self.assertEqual(reply["choices"], ["21%", "23%", "25%", "Cancelar"])
        self.assertEqual(
            bot.request("vinte e sete por cento", voice=True)["steps"][0]["args"],
            {"percent": 27},
        )
        self.assertNotIn("steps", bot.request("vinte e sete"))
        for text in (
            "não ponhas o volume nos vinte e tal",
            "põe o volume nos 100 e tal",
            "mete o som nos 30 e poucos e abre a Steam",
        ):
            self.assertEqual(Session().request(text), {"status": "rejected"})
