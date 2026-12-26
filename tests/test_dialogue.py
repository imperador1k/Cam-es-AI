import unittest

from camoes import Session


class DialogueTests(unittest.TestCase):
    def test_conflicts_invalidate_entire_plan(self):
        for phrase in [
            "abre o Kodi e pausa e retoma",
            "baixa o som e aumenta o volume",
            "mete o volume a 20 e mete o volume a 70",
            "silencia e repõe o som",
            "abre o YouTube e fecha o YouTube",
            "minimiza a janela e maximiza a janela",
            "pausa e play pause",
            "próxima música e música anterior",
        ]:
            with self.subTest(phrase=phrase):
                self.assertEqual(Session().request(phrase), {"status": "rejected"})

    def test_indirect(self):
        session = Session()
        for phrase in [
            "Epá, isto está demasiado alto.",
            "Quase que não se ouve nada.",
            "Mete aí qualquer coisa para ouvir",
        ]:
            reply = session.request(phrase)
            self.assertEqual(reply["status"], "clarify")
            self.assertIn("question", reply)
            self.assertNotIn("steps", reply)
            answer = session.request("sim")
            if "ouvir" in phrase:
                self.assertEqual(answer, {"status": "rejected"})
            else:
                self.assertEqual(
                    answer["steps"][0]["args"], {"delta": 5 if "ouve" in phrase else -5}
                )
            self.assertEqual(session.request("sim"), {"status": "rejected"})

    def test_polite(self):
        for text, expected in [
            ("Importas-te de baixar o som em dois pontos?", -2),
            ("Podias subir o volume?", 5),
            ("Dá para reduzir o som?", -5),
        ]:
            self.assertEqual(
                Session().request(text)["steps"][0]["args"], {"delta": expected}
            )

    def test_no_partial_clarification(self):
        for text in [
            "não podes abrir a steam",
            "abre o Kodi e isto está muito alto",
            "podias baixar o volume em -5",
            "ele perguntou se podes abrir o kodi",
        ]:
            self.assertEqual(Session().request(text), {"status": "rejected"})
