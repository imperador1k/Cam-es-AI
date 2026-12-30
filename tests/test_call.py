import io
import json
import unittest
from unittest.mock import Mock, patch

from camoes.call import addressed, listen_once, stop_requested
from camoes.hybrid import worker
from camoes.voice import NoSpeech
from scripts.tv_remote import session


class CallTests(unittest.TestCase):
    def test_prefix(self):
        for phrase in (
            "Camões, abre o YouTube",
            "Ó Camões abre o YouTube",
            "Ei, Camoes! abre o YouTube",
        ):
            self.assertEqual(addressed(phrase), "abre o YouTube")
        for phrase in (
            "Abre a Steam",
            "Camões",
            "Camões...",
            "não, Camões, abre",
            "vamos abrir",
            "Camões, /voz",
            "Camões, abre\nSteam",
            "CamõesX abre",
        ):
            self.assertIsNone(addressed(phrase), phrase)

    def test_no_wake_word_in_prompt(self):
        from camoes.voice import transcribe

        with patch("camoes.voice.subprocess.run") as run:
            run.return_value.stdout = b"teste"
            transcribe(bytes(3200), "model", context="call", fast=True)
            args = run.call_args.args[0]
            self.assertNotIn("camões", args[args.index("--prompt") + 1].casefold())

    def test_plural_guide(self):
        from camoes.hybrid import Hybrid

        result = Hybrid().request("listas de comandos", voice=True)
        self.assertIn("1.", result["message"])
        self.assertNotIn("suggestion", result)

    def test_negation_preserved(self):
        self.assertEqual(addressed("Camões, não abras a Steam."), "não abras a Steam.")

    def test_missing_model_never_records(self):
        with (
            patch("camoes.call.Path.is_file", return_value=False),
            patch("camoes.call.record") as record,
        ):
            with self.assertRaisesRegex(ValueError, "modelo"):
                listen_once(Mock())
            record.assert_not_called()

    def test_ignore_unrelated(self):
        bot = Mock()
        bot.request.return_value = {"message": "ok", "suggestion": "youtube"}
        with (
            patch("camoes.call.Path.is_file", return_value=True),
            patch("camoes.call.shutil.which", return_value="whisper-cli"),
            patch("camoes.call.record", side_effect=[NoSpeech(), b"noise", b"cmd"]),
            patch(
                "camoes.call.transcribe",
                side_effect=["conversa privada", "Camões, abre o YouTube"],
            ),
        ):
            result = listen_once(bot)
        self.assertFalse(result["listen_again"])
        self.assertNotIn("privada", str(result))
        bot.request.assert_called_once_with("abre o YouTube", voice=True)

    def test_stop(self):
        bot = Mock()
        with (
            patch("camoes.call.Path.is_file", return_value=True),
            patch("camoes.call.shutil.which", return_value="whisper-cli"),
            patch("camoes.call.record", return_value=b"pcm"),
            patch("camoes.call.transcribe", return_value="Camões, para de ouvir."),
        ):
            self.assertEqual(listen_once(bot), {"message": "Escuta terminada."})
        bot.request.assert_not_called()

    def test_disconnect(self):
        import os

        from camoes.call import Deadline

        read_fd, write_fd = os.pipe()
        with os.fdopen(read_fd) as source, patch("sys.stdin", source):
            deadline = Deadline()
            os.close(write_fd)
            self.assertTrue(deadline.is_set())

    def test_stop_without_name(self):
        with (
            patch("camoes.call.Path.is_file", return_value=True),
            patch("camoes.call.shutil.which", return_value="whisper-cli"),
            patch("camoes.call.record", return_value=b"pcm"),
            patch("camoes.call.transcribe", return_value="Para de ouvir."),
        ):
            self.assertEqual(listen_once(Mock()), {"message": "Escuta terminada."})

    def test_misheard_stop(self):
        self.assertTrue(stop_requested("É moinhos para de ouvir."))
        self.assertTrue(stop_requested("Camões, pra de ouvir."))
        self.assertFalse(stop_requested("Camões, quero ouvir música."))

    def test_deadline(self):
        with (
            patch("camoes.call.Path.is_file", return_value=True),
            patch("camoes.call.shutil.which", return_value="whisper-cli"),
            patch("camoes.call.time.monotonic", side_effect=[0, 1, 31]),
            patch("camoes.call.record", return_value=b"pcm"),
            patch("camoes.call.transcribe") as decode,
        ):
            self.assertIn("Sem voz", listen_once(Mock())["message"])
            decode.assert_not_called()

    def test_worker_no_speech_on_timeout(self):
        with (
            patch("sys.stdin", io.StringIO('"/escuta"\n')),
            patch("sys.stdout", new_callable=io.StringIO) as out,
            patch("camoes.hybrid.listen_once", return_value={"message": "Sem voz"}),
            patch("camoes.hybrid.speak") as speak,
        ):
            worker()
            self.assertEqual(json.loads(out.getvalue()), {"message": "Sem voz"})
            speak.assert_not_called()

    def run_session(self, inputs, replies):
        client = Mock()
        proc = Mock(
            stdin=io.StringIO(),
            stdout=io.StringIO("".join(json.dumps(reply) + "\n" for reply in replies)),
        )
        with patch("builtins.input", side_effect=inputs):
            session(client, proc)
        self.assertFalse(client.mock_calls)
        return proc.stdin.getvalue().splitlines()

    def test_limited(self):
        again = {"message": "ok", "listen_again": True}
        self.assertEqual(
            self.run_session(["/continuo", "/sair"], [again] * 6), ['"/escuta"'] * 6
        )
        self.assertEqual(self.run_session(["/escuta", "/sair"], [again]), ['"/escuta"'])

    def test_old_panel_and_stop(self):
        self.assertEqual(
            self.run_session(["/continuo", "/sair"], [{"message": "fim"}]),
            ['"/escuta"'],
        )

    def test_confirmation_stops_recording(self):
        self.assertEqual(
            self.run_session(
                ["/continuo", "sim", "/sair"],
                [{"message": "ok", "suggestion": "youtube", "listen_again": True}],
            ),
            ['"/escuta"'],
        )


class VoiceCheckTests(unittest.TestCase):
    def run_check(self, text, pcm=b"\x00\x04" * 3200, installed=True):
        with (
            patch("sys.stdin", io.StringIO('"/testevoz"\n')),
            patch("sys.stdout", new_callable=io.StringIO) as out,
            patch("camoes.call.record", return_value=pcm) as record,
            patch("camoes.call.Path.is_file", return_value=installed),
            patch("camoes.call.shutil.which", return_value="whisper-cli"),
            patch("camoes.call.transcribe", return_value=text) as decode,
            patch("camoes.hybrid.Hybrid.request") as request,
            patch("camoes.hybrid.speak") as speak,
        ):
            worker()
            record.assert_called_once_with("acer", 250, full=True)
            request.assert_not_called()
            speak.assert_not_called()
            reply = json.loads(out.getvalue())
            self.assertEqual(set(reply), {"message"})
            self.assertIn("RMS", reply["message"])
            self.assertEqual(decode.called, bool(text))
            return reply["message"]

    def test_success(self):
        for phrase in ("Camões, lista de comandos.", "Ó Camões, listas de comandos!"):
            self.assertIn("/escuta", self.run_check(phrase))

    def test_signal_without_model(self):
        self.assertIn("modelo", self.run_check(None, installed=False))

    def test_silence_and_low_gain(self):
        self.assertIn("digital", self.run_check(None, bytes(6400)))
        self.assertIn("limiar", self.run_check(None, b"\x20\x00" * 3200))

    def test_unrelated_audio_stays_private(self):
        self.assertIn("/voz", self.run_check("lista de comandos"))
        result = self.run_check("Camões, abre o YouTube")
        self.assertIn("Reconheci o nome", result)
        self.assertNotIn("YouTube", result)
