import unittest

from camoes import Session


class LanguageTests(unittest.TestCase):
    def test_families(self):
        for phrase, action in [
            ("Consegues lançar o YouTube para mim?", "app.launch"),
            ("Mostra a temperatura da máquina", "system.temperature"),
            ("Toca a faixa anterior", "media.transport"),
            ("Indica os graus do CPU", "system.temperature"),
            ("Suspende a reprodução", "media.pause"),
            ("Inverte o silêncio", "audio.toggle"),
            ("Mostra o IP local", "system.ip"),
            ("Maximiza a aplicação atual", "window.maximize"),
            ("Esconde a app aberta", "window.minimize"),
            ("Quero voltar ao menu da Adega", "app.home"),
            ("Quantos gigabytes livres no computador?", "system.disk"),
            ("Verifica a RAM livre", "system.ram"),
        ]:
            with self.subTest(phrase=phrase):
                self.assertEqual(
                    Session().request(phrase)["steps"][0]["action"], action
                )

    def test_underspecified(self):
        for phrase in [
            "mete a música",
            "põe o vídeo",
            "queria lançar o terminal",
            "inicia a calculadora",
            "a rádio já está ligada",
            "quero o volume a menos cinco",
        ]:
            self.assertEqual(Session().request(phrase), {"status": "rejected"})

    def test_courtesy(self):
        for phrase in [
            "Ó Camões, por gentileza abre a Steam",
            "Se não te importas, abre a Steam",
            "Quando puderes inicia a Steam",
            "Bora lá abrir a Steam",
        ]:
            self.assertEqual(
                Session().request(phrase)["steps"],
                [{"action": "app.launch", "args": {"id": "steam"}}],
            )
        for phrase in [
            "Se não te importas não abras a Steam",
            "Se abrires a Steam",
            "Quando puderes não faças pausa",
            "O João pediu para abrir a Steam",
            "Amanhã abro a Steam",
            "Camões, quem abriu a Steam?",
        ]:
            self.assertEqual(Session().request(phrase), {"status": "rejected"})

    def test_short_volume(self):
        for phrase, expected in [
            ("Mais um ponto no som", {"delta": 1}),
            ("Menos quatro pontos de volume", {"delta": -4}),
            ("Volume nos vinte e sete", {"percent": 27}),
        ]:
            self.assertEqual(Session().request(phrase)["steps"][0]["args"], expected)
