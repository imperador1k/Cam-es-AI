import unittest
from unittest.mock import patch

from camoes.assistant import Assistant
from camoes.chat import Chat
from camoes.hybrid import Hybrid


class TopicsTests(unittest.TestCase):
    @patch("camoes.chat.Chat.generate", side_effect=AssertionError)
    def test_sala(self, generate):
        bot = Hybrid()
        for text in ("olá", "eu nao quero musica", "nenhuma"):
            reply = bot.request(text)
            self.assertNotIn("suggestion", reply)
            self.assertNotIn("música", reply["message"])
        self.assertNotIn("música", bot.request("o que posso fazer agora?")["message"])
        generate.assert_not_called()

    def test_decline_cancels_pending(self):
        bot = Assistant()
        bot.request("quero ouvir música")
        bot.request("nenhuma")
        self.assertFalse(bot.session.question_kind)
        self.assertNotIn("steps", bot.request("sim"))

    def test_visible_indices(self):
        for choice in ["2", "jogar"]:
            bot = Assistant()
            bot.request("Não me apetece ouvir música agora.")
            ideas = bot.request("O que posso fazer agora?")
            self.assertEqual(ideas["choices"][1], "Mostra os jogos")
            self.assertEqual(bot.request(choice)["steps"][0]["action"], "games.list")

    def test_new_session(self):
        chat = Chat()
        chat.history.append(("música", "Que música?"))
        chat.ask("sem música")
        self.assertFalse(chat.history)
        self.assertNotIn("ouvir", chat.ask("o que posso fazer agora?"))
        self.assertIn("ouvir", Chat().ask("o que posso fazer agora?"))

    @patch("camoes.chat.Chat.generate", return_value="A mesma coisa.")
    def test_no_seed_or_loop(self, generate):
        chat = Chat()
        chat.ask("Como estás?")
        self.assertNotIn("música", generate.call_args.args[0])
        self.assertNotEqual(chat.ask("Que horas são?"), "A mesma coisa.")
        self.assertFalse(chat.history)
