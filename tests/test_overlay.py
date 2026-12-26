import os
import signal
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from camoes.guide_service import command
from camoes.overlay import Guide
from scripts.acer import sessions
from scripts.install import install


class Kiosk(unittest.TestCase):
    def test_ssh_is_not_a_local_session(self):
        with patch(
            "scripts.acer.query",
            side_effect=[
                "1 123 kiosk\n2 456 other\n3 123 kiosk",
                "Type=tty\nRemote=yes\nActive=yes",
                "Type=x11\nRemote=no\nActive=yes",
            ],
        ):
            self.assertEqual(sessions(123), "x11 ativa")

    def test_service(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            for env in ({}, {"DISPLAY": "localhost:10.0"}):
                with self.assertRaises(ValueError):
                    command("start", env, home)
            app = install(home)
            args = command("start", {"DISPLAY": ":1", "SECRET": "private"}, home)
            self.assertEqual(args[-2:], [str(app), "--overlay-service"])
            self.assertNotIn("private", " ".join(args))
            self.assertIn("--signal=USR1", command("show", {}, home))

    @unittest.skipUnless(os.getenv("DISPLAY"), "requer Xvfb")
    def test_expiry(self):
        import tkinter as tk

        root = tk.Tk()
        self.addCleanup(root.destroy)
        guide = Guide(root, 100)
        guide.show()
        root.update()
        self.assertTrue(root.winfo_viewable())
        guide.show()
        root.after(160, root.quit)
        root.mainloop()
        self.assertFalse(root.winfo_viewable())

    @unittest.skipUnless(os.getenv("DISPLAY"), "requer Xvfb")
    def test_installed_service(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock,
        ):
            path = tmp + "/ready"
            sock.bind(path)
            sock.settimeout(5)
            app = install(Path(tmp))
            env = dict(os.environ, HOME=tmp, NOTIFY_SOCKET=path)
            with subprocess.Popen([app, "--overlay-service"], env=env, cwd=tmp) as proc:
                try:
                    self.assertEqual(sock.recv(100), b"READY=1")
                    proc.send_signal(signal.SIGUSR1)
                    with self.assertRaises(subprocess.TimeoutExpired):
                        proc.wait(timeout=0.25)
                finally:
                    proc.terminate()
