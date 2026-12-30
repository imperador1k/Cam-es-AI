import unittest
from unittest.mock import Mock, patch

from scripts.tv_remote import Client, Problem, prompt, select


class TVRemote(unittest.TestCase):
    def test_exact_only(self):
        for text in ["abre o YouTube", "YouTube", "abrir o youtube"]:
            self.assertEqual(select(text), "youtube")
        for text in [
            "sim",
            "não abras o youtube",
            "youtube e spotify",
            "youtube;ls",
            "youtube.com",
            "Abre o spotifi",
        ]:
            self.assertIsNone(select(text))

    def test_cancel(self):
        client = Mock(token="test")
        with (
            patch(
                "builtins.input",
                side_effect=["youtube", "não", "youtube", "sim", "/sair"],
            ),
            patch("scripts.tv_remote.time.monotonic", side_effect=[0, 1, 31]),
        ):
            prompt(client)
        client.launch.assert_not_called()

    @patch("scripts.tv_remote.probe", return_value={})
    def test_manual(self, probe):
        client = Mock(token="test")
        with patch("builtins.input", side_effect=["abre o youtube", "sim", "/sair"]):
            prompt(client)
        client.launch.assert_called_once_with("youtube")

    def client(self, result):
        c = Client.__new__(Client)
        c.token = "test"
        c.call = Mock(
            side_effect=[
                {"controller": None},
                {"controller": {"generation": 4, "role": "OWNER"}, "in_control": True},
                result,
                {},
            ]
        )
        return c

    def test_release(self):
        for result in [
            {"mode": "simulation"},
            {
                "mode": "linux-pilot",
                "dispatch": "launched",
                "generation": 5,
                "action": "app.launch",
                "status": "accepted",
            },
            Problem("busy"),
        ]:
            client = self.client(result)
            with self.assertRaises(Problem):
                client.launch("youtube")
            client.call.assert_called_with("control/release", {"generation": 4})
            self.assertEqual(client.call.call_count, 4)

    def test_no_takeover(self):
        client = self.client({})
        client.call.side_effect = [{"controller": {"role": "ADMIN"}}]
        with self.assertRaises(Problem):
            client.launch("youtube")
        client.call.assert_called_once_with("status")
