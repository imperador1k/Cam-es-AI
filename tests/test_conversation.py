import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from camoes.acer_audio import SOURCE, route
from camoes.assistant import Assistant
from camoes.conversation import Conversation, main, speak
from camoes.library import Game
from camoes.nearby import nearby
from camoes.recommend import Recommendations
from scripts.install import install


class ConversationTests(unittest.TestCase):
    def test_suggest_and_select(self):
        bot = Assistant()
        answer = bot.request("Camões, abre o spotifi.", voice=True)
        self.assertNotIn("steps", answer)
        self.assertEqual(answer["choices"], ["Abre o Spotify", "Cancelar"])
        self.assertEqual(
            bot.request("um", voice=True)["steps"][0]["args"], {"id": "spotify"}
        )
        self.assertIn("Baixa o volume", nearby("baixa o volme"))

    def test_negative_or_compound(self):
        for phrase in (
            "não abre o spotifi",
            "abre o spotifi e apaga",
            "volume a 30",
            "fecha o spotifi",
            "abre o spotifi?",
        ):
            self.assertFalse(nearby(phrase))

    def test_request_expires(self):
        now = [0]
        picks = Recommendations(lambda: now[0])
        self.assertTrue(picks.accepts("recomenda-me um jogo para 2"))
        self.assertTrue(picks.accepts("outro"))
        self.assertTrue(picks.accepts("e para três?"))
        self.assertEqual(picks.players, 3)
        now[0] = 60
        self.assertFalse(picks.accepts("outro"))
        self.assertFalse(picks.accepts("sugere um jogo para 17"))

    @patch(
        "camoes.library.scan",
        return_value=[
            Game("Steam", "A", (2,)),
            Game("PS2", "B", (3,)),
            Game("Steam", "C"),
        ],
    )
    def test_group(self, scan):
        chat = Conversation(Assistant())
        self.assertIn("A (Steam)", chat.request("sugere um jogo para dois")["message"])
        self.assertIn("todos", chat.request("outro")["message"])
        self.assertIn("B (PS2)", chat.request("e para três?")["message"])
        chat.request("cancelar")
        self.assertNotIn("local", chat.request("outro"))
        self.assertEqual(scan.call_count, 3)

    @patch("camoes.status.describe", return_value="memória")
    def test_single_lookup(self, read):
        chat = Conversation(Assistant())
        self.assertEqual(chat.request("Mostra a RAM")["message"], "memória")
        chat.request("Mostra a RAM e abre o Spotify")
        read.assert_called_once_with("system.ram")

    @patch("camoes.acer_audio.subprocess.run")
    def test_source(self, run):
        run.return_value.stdout = b"Mute: no\n"
        before = os.getenv("PULSE_SOURCE")
        device, env = route("acer")
        self.assertEqual((device, env["PULSE_SOURCE"]), ("pulse", SOURCE))
        self.assertEqual(os.getenv("PULSE_SOURCE"), before)
        run.return_value.stdout = b"Mute: yes"
        with self.assertRaisesRegex(ValueError, "silenciada"):
            route("acer")
        run.side_effect = OSError()
        with self.assertRaisesRegex(ValueError, "entrada"):
            route("acer")
        self.assertEqual(route("default")[0], "default")

    @patch("camoes.conversation.speak")
    @patch("camoes.conversation.microphone", return_value="lista de comandos")
    def test_explicit_voice(self, mic, reader):
        with patch("builtins.input", side_effect=["", "/sair"]):
            main()
        mic.assert_not_called()
        reader.assert_not_called()
        with patch("builtins.input", side_effect=["", "/sair"]):
            main(spoken=True)
        mic.assert_called_once_with("acer")
        self.assertEqual(reader.call_args.args[0]["status"], "help")

    @patch("camoes.conversation.command")
    @patch("camoes.conversation.Reader")
    def test_read_privacy(self, reader, command):
        reader.return_value.poll.return_value = 0
        speak({"message": "Guardar «frase privada»?"})
        self.assertNotIn("privada", reader.call_args.args[0])
        self.assertEqual(reader.call_args.args[1], "calma")
        reader.return_value.stop.assert_called_once()

    def test_installed(self):
        with tempfile.TemporaryDirectory() as home:
            exe = install(Path(home))
            result = subprocess.run(
                [exe, "--conversa"],
                env=dict(os.environ, HOME=home),
                input="abre o spotifi\n1\n/sair\n",
                text=True,
                capture_output=True,
                check=True,
                timeout=10,
            )
            self.assertIn("Simulação — abrir Spotify", result.stdout)

    def test_direct_capture(self):
        from camoes.voice import RATE, record

        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder) / "parec"
            exe.write_text(
                '#!/bin/sh\ncase "$*" in *--device='
                + SOURCE
                + ") head -c 256000 /dev/zero ;; *) exit 1 ;; esac\n"
            )
            exe.chmod(0o700)
            with (
                patch.dict(os.environ, PATH=folder + ":" + os.environ["PATH"]),
                patch("camoes.voice.route", return_value=("pulse", dict(os.environ))),
            ):
                self.assertEqual(len(record("acer", 250, full=True)), 7 * RATE * 2)
