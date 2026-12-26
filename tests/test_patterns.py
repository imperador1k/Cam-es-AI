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
