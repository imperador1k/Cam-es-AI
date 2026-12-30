import unittest
from unittest.mock import patch

from camoes.assistant import Assistant
from camoes.hybrid import Hybrid


class Activities(unittest.TestCase):
    def setUp(self):
        self.bot = Hybrid()

    @patch("camoes.chat.Chat.generate", side_effect=AssertionError)
    def test_video_by_voice_without_model(self, generate):
        reply = self.bot.request("Ó Camões, apetece-me ver um vídeo.", True)
        self.assertNotIn("suggestion", reply)
        self.assertIn("2. Abre a RTP Play", reply["message"])
        self.assertEqual(self.bot.request("A segunda opção", True)["suggestion"], "rtp")
        generate.assert_not_called()

    def test_music_after_ideas(self):
        self.bot.request("O que posso fazer agora?")
        menu = self.bot.request("ouvir")
        self.assertIn("3. Abre a rádio", menu["message"])
        self.assertNotIn("suggestion", menu)
        self.assertEqual(self.bot.request("a terceira")["suggestion"], "radio")

    def test_games(self):
        for choice, app in [
            ("2", "steam"),
            ("a terceira", "lutris"),
            ("RetroArch", "retroarch"),
        ]:
            reply = self.bot.request("Bora jogar?")
            self.assertNotIn("suggestion", reply)
            self.assertEqual(self.bot.request(choice)["suggestion"], app)

    def test_negative_clears_menu(self):
        self.bot.request("Quero ver qualquer coisa")
        reply = self.bot.request("Camões, não abras o YouTube!")
        self.assertEqual(reply, {"message": "Está bem, não vou abrir nada."})
        self.assertFalse(self.bot.local.bot.options)
        self.assertNotIn("suggestion", self.bot.request("sim"))

    def test_ordinal_follows_visible_options(self):
        bot = Assistant()
        bot.request("Sem música")
        bot.request("O que posso fazer agora?")
        self.assertEqual(bot.request("a segunda")["steps"][0]["action"], "games.list")

    def test_expiry_and_cancel(self):
        for answer in ["cancelar", "nenhuma", "não"]:
            bot = Assistant()
            bot.request("vamos jogar")
            bot.request(answer)
            self.assertNotIn("steps", bot.request("a segunda"))
        bot = Assistant(clock=lambda: 0)
        bot.request("vamos jogar")
        bot.clock = lambda: 60
        self.assertNotIn("steps", bot.request("a segunda"))

    def test_no_partial_matches(self):
        for text in [
            "quero ver vídeos sem abrir o youtube",
            "quero jogar ou ver um vídeo",
            "quero ver um vídeo e baixar o som",
            "não quero jogar",
        ]:
            self.assertFalse(Assistant().request(text).get("activity"))
