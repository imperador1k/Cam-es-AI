import io
import subprocess
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import Mock, patch

from camoes import observe
from scripts import tv_remote as remote


class WindowTests(unittest.TestCase):
    @patch("camoes.observe.shutil.which", return_value="/usr/bin/xprop")
    @patch("camoes.observe.query")
    def test_only_new_classes(self, query, which):
        query.side_effect = [
            "_NET_CLIENT_LIST(WINDOW): window id # 0x11, 0x22",
            'WM_CLASS(STRING) = "Navigator", "Firefox"',
        ]
        self.assertIn(b"firefox", observe.windows({17})[34])
        query.assert_called_with("xprop", "-id", "0x22", "WM_CLASS")

    @patch("camoes.observe.shutil.which", return_value=None)
    @patch("camoes.observe.subprocess.run")
    def test_wmctrl_privacy(self, run, which):
        run.return_value = SimpleNamespace(
            stdout=b"0x0000ba  0 spotify.Spotify host PRIVATE TITLE\n"
        )
        self.assertEqual(observe.inspect("spotify"), {"ids": [186]})
        run.side_effect = subprocess.CalledProcessError(-11, "wmctrl")
        self.assertEqual(observe.inspect("youtube"), {})

    @patch("camoes.observe.time.sleep")
    @patch("camoes.observe.windows")
    def test_two_samples(self, windows, sleep):
        windows.side_effect = [
            {1: [b"firefox"]},
            {1: [b"firefox"], 2: [b"firefox"]},
            {2: [b"firefox"]},
        ]
        self.assertEqual(observe.inspect("youtube", [1]), {"window": "new"})
        self.assertEqual(windows.call_count, 3)

    @patch("camoes.observe.time.monotonic", side_effect=[0, 8, 9, 17])
    @patch("camoes.observe.windows", return_value={1: [b"firefox"], 2: [b"kodi"]})
    def test_existing_and_brief(self, windows, clock):
        self.assertEqual(observe.inspect("youtube", [1]), {"window": "unknown"})
        self.assertEqual(observe.inspect("kodi", [1]), {"window": "brief"})

    @patch("camoes.observe.query", return_value="left 25% right 30%")
    def test_volume(self, query):
        self.assertEqual(observe.inspect("volume"), {"volume": 30})


class RemoteTests(unittest.TestCase):
    @patch("scripts.tv_remote.probe")
    def test_missing_result_does_not_repeat(self, probe):
        probe.side_effect = [{"ids": [3]}, {}]
        client = Mock()
        with redirect_stdout(io.StringIO()) as output:
            remote.observed(client, "youtube")
        client.press.assert_called_once_with("youtube")
        self.assertIn("indisponível", output.getvalue())

    @patch("scripts.tv_remote.probe")
    def test_volume_mismatch(self, probe):
        probe.side_effect = [{"volume": 40}, {"volume": 40}]
        client = Mock()
        with redirect_stdout(io.StringIO()) as output:
            remote.observed(client, "-5")
        client.press.assert_called_once_with("-5")
        self.assertIn("esperado 35%", output.getvalue())

    @patch("scripts.tv_remote.probe")
    @patch("scripts.tv_remote.Client")
    def test_diagnose_without_login(self, client, probe):
        probe.return_value = {"wmctrl": True, "x11": True, "firefox": True, "volume": 0}
        self.assertTrue(remote.diagnose())
        client.return_value.check.assert_called_once_with()
        client.return_value.login.assert_not_called()
        client.return_value.press.assert_not_called()
        client.side_effect = FileNotFoundError()
        self.assertFalse(remote.diagnose())

    @patch(
        "scripts.tv_remote.pwd.getpwnam",
        return_value=SimpleNamespace(pw_uid=1001, pw_dir="/home/test"),
    )
    @patch("scripts.tv_remote.subprocess.run")
    def test_probe_timeout(self, run, account):
        run.side_effect = subprocess.TimeoutExpired("sudo", 5)
        self.assertEqual(remote.probe("youtube"), {})
        self.assertIn("--observe", run.call_args.args[0])
