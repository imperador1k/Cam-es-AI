import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from camoes import Session
from camoes.feedback_cli import manage
from camoes.learning import NEGATIVE, Feedback

PHRASE = "Põe a minha seleção favorita"
COMMAND = "abre o spotify"


class LearningTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = Feedback(Path(folder.name) / "local" / "feedback.sqlite3")
        self.addCleanup(self.store.close)
        self.ask = Session(feedback=self.store).request

    def add(self, text=PHRASE, answer=COMMAND, state="approved"):
        key = self.store.submit(text, answer, consent=True)
        self.store.decide(key, state)
        return key

    def activate(self):
        self.store.activate(self.store.compare())

    def test_opt_in(self):
        self.assertIsNone(self.store.submit(PHRASE, COMMAND))
        self.assertEqual(self.ask(PHRASE), {"status": "rejected"})
        with (
            patch("builtins.input", side_effect=[COMMAND, "n"]),
            patch("builtins.print"),
        ):
            manage(self.store, "/corrigir", PHRASE)
        self.assertFalse(self.store.path.exists())

    def test_consent_review_activate(self):
        key = self.store.submit(PHRASE, COMMAND, consent=True)
        with self.assertRaises(ValueError):
            self.store.compare()
        self.store.decide(key, "approved")
        self.assertEqual(self.store.suggest(PHRASE), NEGATIVE)
        self.activate()
        self.store.close()
        if os.name == "posix":
            self.assertEqual(self.store.path.stat().st_mode & 0o777, 0o600)
        answer = self.ask(PHRASE)
        self.assertNotIn("steps", answer)
        self.assertIn("spotify", answer["question"])
        self.assertEqual(self.ask("sim")["steps"][0]["args"], {"id": "spotify"})
        self.assertEqual(self.ask("sim"), {"status": "rejected"})
        self.assertEqual(Session().request(PHRASE), {"status": "rejected"})

    def test_revocation(self):
        key = self.add()
        self.activate()
        self.ask(PHRASE)
        self.store.decide(key, "delete")
        self.assertEqual(self.ask("sim"), {"status": "rejected"})
        self.store.rollback()
        self.assertEqual(self.store.rows(), [])

    def test_invalid_examples(self):
        for phrase, command in [
            (PHRASE, "abre o terminal"),
            (PHRASE, "fecha o Kodi"),
            (PHRASE, "mete o volume a -5"),
            ("não ponhas a seleção", COMMAND),
            ("volume a 130%", COMMAND),
            ("palavra passe 123", COMMAND),
            ("abre a rádio e pausa", COMMAND),
        ]:
            with self.assertRaises(ValueError):
                self.store.submit(phrase, command, consent=True)

    def test_duplicate(self):
        self.add()
        with self.assertRaises(ValueError):
            self.add(PHRASE.upper() + "!", "pausa")

    def test_no_bypass(self):
        self.add()
        self.activate()
        for text in [
            "não " + PHRASE,
            PHRASE + "?",
            PHRASE + " e pausa",
            PHRASE + " 5",
            "ontem " + PHRASE,
        ]:
            self.assertEqual(self.ask(text), {"status": "rejected"})
        self.assertEqual(self.ask("abre o terminal")["status"], "maintenance_required")

    def test_near_neighbour_and_revert(self):
        self.add()
        self.add("Põe a minha seleção favorita agora", COMMAND, "test")
        self.activate()
        self.assertEqual(self.store.suggest("Põe a minha seleção favorita"), COMMAND)
        self.assertEqual(self.store.suggest("Põe a minha seleçao favoritta"), COMMAND)
        self.store.rollback()
        self.assertEqual(self.store.suggest(PHRASE), NEGATIVE)
        self.store.rollback()
        self.assertEqual(self.store.suggest(PHRASE), COMMAND)
        self.assertEqual(self.store.rows()[1].active, 0)

    def test_regression_blocks_activation(self):
        self.add()
        self.add("Põe a minha seleção favoritta", NEGATIVE, "test")
        report = self.store.compare()
        self.assertFalse(report["allowed"])
        with self.assertRaises(ValueError):
            self.store.activate(report)

    def test_stale_report(self):
        self.add()
        report = self.store.compare()
        self.add("quero descansar", "silencia")
        with self.assertRaises(ValueError):
            self.store.activate(report)

    def test_exact_correction(self):
        self.add("abre o Kodi", "abre a Steam")
        self.activate()
        self.assertIn("steam", self.ask("abre o Kodi")["question"])
        self.assertEqual(self.ask("não")["status"], "cancelled")
        self.assertEqual(
            self.ask("abre o spotify")["steps"][0]["args"], {"id": "spotify"}
        )

    def test_ignore(self):
        self.add("pausa a musica", NEGATIVE)
        self.activate()
        self.assertEqual(self.ask("pausa a música"), {"status": "rejected"})

    def test_change_in_another_session(self):
        key = self.add()
        self.activate()
        variant = "põe a minha seleção favoritta"
        self.assertEqual(self.store.suggest(variant), COMMAND)
        second = Feedback(self.store.path)
        self.addCleanup(second.close)
        second.decide(key, "delete")
        self.assertEqual(self.store.suggest(variant), NEGATIVE)

    def test_semantic_equivalence(self):
        self.add()
        self.add("põe a minha seleção favoritta", "inicia o Spotify", "test")
        result = self.store.compare()
        self.assertEqual(result["new"], (1, 0))
        self.assertTrue(result["allowed"])

    def test_clear(self):
        self.add()
        self.activate()
        with patch("builtins.input", return_value="não"):
            manage(self.store, "/limpar", None)
        self.assertEqual(self.store.suggest(PHRASE), COMMAND)
        self.store.clear()
        self.assertFalse(self.store.rows())
        self.store.rollback()
        self.assertFalse(self.store.rows())

    def test_whole_chat(self):
        from io import StringIO

        from camoes.__main__ import main

        values = [
            PHRASE,
            "/corrigir",
            COMMAND,
            "sim",
            "/rever",
            "t",
            "/treinar",
            "sim",
            PHRASE,
            "sim",
            "",
        ]
        with (
            patch.dict(os.environ, {"XDG_DATA_HOME": str(self.store.path.parent)}),
            patch("sys.argv", ["camoes", "--chat"]),
            patch("builtins.input", side_effect=values),
            patch("sys.stdout", new_callable=StringIO) as out,
        ):
            main()
        self.assertIn("Queres dizer «abre o spotify»?", out.getvalue())
        self.assertIn("Simulação — abrir Spotify.", out.getvalue())

    def test_identical_retraining_keeps_previous_model(self):
        self.add()
        self.activate()
        self.add("hora das partidas", "abre a steam")
        self.activate()
        self.assertFalse(self.store.compare()["changed"])
        self.activate()
        self.store.rollback()
        self.assertEqual(self.store.suggest(PHRASE), COMMAND)
        self.assertEqual(self.store.suggest("hora das partidas"), NEGATIVE)

    def test_approval_is_not_consent_to_execute(self):
        self.add()
        self.activate()
        self.ask(PHRASE)
        self.assertEqual(self.ask("sim e abre o terminal"), {"status": "rejected"})
        self.assertEqual(self.ask("sim"), {"status": "rejected"})

    def test_new_examples_do_not_override_older_ones_without_activation(self):
        self.add()
        self.activate()
        self.add("hora das partidas", "abre a steam")
        self.assertEqual(self.store.suggest("hora das partidas"), NEGATIVE)
        self.assertEqual(self.store.suggest(PHRASE), COMMAND)
