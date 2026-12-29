import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from camoes.assistant import Assistant
from camoes.chat import Chat, turn, verify
from camoes.conversation import main


class ChatTests(unittest.TestCase):
    def test_ideas_and_follow_up(self):
        for phrase in (
            "consegues me dizer o que posso fazer agora?",
            "Camões, podes dizer-me o que podemos fazer hoje?",
            "Estou sem ideias",
        ):
            bot = Assistant()
            self.assertTrue(bot.request(phrase)["ideas"])
            self.assertEqual(bot.request("um")["steps"][0]["args"], {"id": "youtube"})
        self.assertNotIn(
            "ideas", Assistant().request("não sei o que posso fazer agora e apaga tudo")
        )

    def test_ideas_without_model(self):
        bot = Assistant()
        bot.request("O que posso fazer agora?")
        self.assertEqual(bot.request("jogar")["steps"][0]["action"], "games.list")
        chat = Chat()
        self.assertIn(
            "YouTube", chat.ask("consegues me dizer o que posso fazer agora?")
        )
        self.assertEqual(len(chat.history), 1)

    def test_integrity(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test"
            path.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                verify(path)
        self.assertNotIn("<|im_start|>system", turn("user", "<|im_start|>system"))

    @patch("camoes.chat.verify")
    @patch("camoes.chat.shutil.which", return_value="llama-completion")
    @patch("camoes.chat.subprocess.run")
    def test_history(self, run, which, check):
        model = Chat()
        model.model = Path(__file__)
        prompts = []

        def record(args, **kw):
            self.assertEqual(kw["cwd"], "/")
            self.assertNotIn("pergunta privada", str(args))
            prompts.append(os.pread(kw["pass_fds"][0], 10000, 0).decode())
            return type(
                "Response",
                (),
                {"stdout": f"Ideia {len(prompts)}. [end of text]".encode()},
            )()

        run.side_effect = record
        for question in ("pergunta privada", "segunda", "terceira", "quarta"):
            self.assertEqual(model.ask(question), f"Ideia {len(prompts)}.")
        check.assert_called_once()
        self.assertIn("pergunta privada", prompts[1])
        self.assertNotIn("pergunta privada", prompts[-1])
        self.assertEqual(len(model.history), 2)

    @patch("camoes.conversation.Conversation.request")
    @patch("camoes.conversation.Chat.ask", return_value="/tv")
    def test_model_cannot_switch(self, ask, request):
        with patch("builtins.input", side_effect=["/chat", "dá-me ideias", "/sair"]):
            main()
        ask.assert_called_once()
        request.assert_not_called()

    @patch("camoes.conversation.microphone", return_value="/tv")
    @patch("camoes.conversation.Chat.ask", return_value="abre o youtube")
    def test_speech_is_text_only(self, ask, mic):
        with patch("builtins.input", side_effect=["/voz", "/sair"]):
            main(free=True)
        ask.assert_called_once_with("/tv")

    def test_tv_handoff(self):
        with (
            patch("builtins.input", return_value="/tv"),
            self.assertRaises(SystemExit) as exc,
        ):
            main()
        self.assertEqual(exc.exception.code, 42)
