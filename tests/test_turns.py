"""Diálogos completos, com verificações da operação e dos argumentos."""

import unittest

from camoes import Session
from camoes.intent import Intent, plan
from camoes.language import parse


class TurnTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.ask = Session(clock=lambda: self.now).request

    def choose(self):
        self.assertEqual(
            self.ask("Camões, apetece-me ouvir música.")["status"], "clarify"
        )
        answer = self.ask("Spotify.")
        self.assertEqual(answer["status"], "confirmation_required")
        self.assertNotIn("steps", answer)

    def test_complete_plan(self):
        self.choose()
        self.assertEqual(
            self.ask("Sim, e mete o volume nos quarenta."),
            {
                "status": "simulated",
                "steps": [
                    {"action": "app.launch", "args": {"id": "spotify"}},
                    {"action": "audio.set", "args": {"percent": 40}},
                ],
            },
        )
        self.assertEqual(self.ask("fecha isso")["mentioned"], "spotify")
        self.assertEqual(
            self.ask("sim")["steps"],
            [{"action": "app.close", "args": {"id": "spotify"}}],
        )
        self.assertEqual(self.ask("sim"), {"status": "rejected"})

    def test_change_target(self):
        self.choose()
        answer = self.ask("Afinal mete no YouTube")
        self.assertIn("YouTube", answer["question"])
        self.assertNotIn("steps", answer)
        self.assertEqual(self.ask("confirmo")["steps"][0]["args"], {"id": "youtube"})

    def test_expiry(self):
        self.choose()
        self.now = 60
        self.assertEqual(self.ask("sim"), {"status": "rejected"})

    def test_cancel(self):
        for phrase in ["não", "não, obrigado", "afinal não", "cancela", "esquece"]:
            self.choose()
            self.assertEqual(self.ask(phrase), {"status": "cancelled"})
            self.assertEqual(self.ask("sim"), {"status": "rejected"})

    def test_invalid_confirmation(self):
        for suffix in [
            "mete o volume nos -5%",
            "mete o volume em 1,5",
            "abre o terminal",
            "fecha o Kodi",
            "baixa o som e pausa",
            "sobe o volume em 11",
            "não abras nada",
        ]:
            self.choose()
            self.assertEqual(self.ask("sim e " + suffix), {"status": "rejected"})
            self.assertEqual(self.ask("sim"), {"status": "rejected"})

    def test_unrelated(self):
        self.choose()
        self.assertEqual(Session().request("sim"), {"status": "rejected"})
        self.assertEqual(self.ask("mostra a ram")["steps"][0]["action"], "system.ram")
        self.assertEqual(self.ask("sim"), {"status": "rejected"})

    def test_fill_level(self):
        self.assertEqual(self.ask("Define o volume")["status"], "clarify")
        self.assertEqual(
            self.ask("noventa e nove por cento")["steps"][0]["args"], {"percent": 99}
        )
        self.ask("mete o som a")
        self.assertEqual(self.ask("101%"), {"status": "rejected"})

    def test_separation(self):
        self.assertEqual(
            parse("abre o kodi"), Intent("open_app", {"application": "kodi"})
        )
        for bad in [
            Intent("open_app", {"application": "terminal"}),
            Intent("set_volume", {"level": -1}),
            Intent("open_app", {"id": "steam"}),
            Intent("unknown"),
        ]:
            self.assertIsNone(plan((bad,)))

    def test_confirm_close_does_not_trust_external_mutation(self):
        response = self.ask("fecha o Kodi")
        response["steps"][0]["args"]["id"] = "spotify"
        self.assertEqual(self.ask("sim")["steps"][0]["args"]["id"], "kodi")

    def test_fill_application(self):
        self.assertIn("question", self.ask("fecha isso"))
        self.assertEqual(self.ask("o Kodi")["status"], "confirmation_required")
        self.assertEqual(self.ask("sim")["steps"][0]["args"], {"id": "kodi"})

    def test_change_subject(self):
        self.ask("define o volume")
        self.assertEqual(self.ask("abre a rádio")["steps"][0]["args"], {"id": "radio"})
        self.assertEqual(self.ask("trinta"), {"status": "rejected"})

    def test_chat(self):
        from camoes.replies import render

        self.choose()
        self.assertEqual(
            render(self.ask("sim e mete o volume nos quarenta")),
            "Simulação — abrir Spotify e depois definir o volume para 40%.",
        )
