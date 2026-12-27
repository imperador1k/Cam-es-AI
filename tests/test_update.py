import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import install, update


class Updates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.remote = self.home / "repo"
        self.remote.mkdir()
        self.project = self.home / "projeto"
        (self.remote / "scripts").mkdir()
        shutil.copy(install.ROOT / "scripts/install.py", self.remote / "scripts")
        shutil.copytree(
            install.ROOT / "src/camoes",
            self.remote / "src/camoes",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        update.git(self.remote, "init", "-q", "-b", "main")
        self.commit()
        update.git(self.home, "clone", "-q", str(self.remote), str(self.project))
        self.target = install.install(self.home)
        patcher = patch.object(update, "REMOTE", str(self.remote))
        patcher.start()
        self.addCleanup(patcher.stop)

    def commit(self):
        update.git(self.remote, "add", ".")
        update.git(
            self.remote,
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-qm",
            "fixture",
        )

    def test_roundtrip(self):
        old = self.target.read_bytes()
        data = self.home / ".local/share/camoes/models/example"
        data.parent.mkdir(parents=True)
        data.write_bytes(b"keep")
        (self.remote / "new").touch()
        self.commit()
        update.deploy(self.project, self.home, "ver")
        self.assertEqual(self.target.read_bytes(), old)
        update.deploy(self.project, self.home, "atualizar")
        self.assertEqual(
            update.identify(self.target), update.git(self.remote, "rev-parse", "HEAD")
        )
        update.deploy(self.project, self.home, "atualizar")
        update.deploy(self.project, self.home, "voltar")
        self.assertEqual(self.target.read_bytes(), old)
        self.assertEqual(data.read_bytes(), b"keep")

    def test_reject_broken_and_dirty(self):
        old = self.target.read_bytes()
        (self.remote / "scripts/install.py").write_text("raise SystemExit(1)")
        self.commit()
        with self.assertRaises(subprocess.CalledProcessError):
            update.deploy(self.project, self.home, "atualizar")
        (self.project / "custom").touch()
        with self.assertRaisesRegex(ValueError, "locais"):
            update.deploy(self.project, self.home, "atualizar")
        self.assertEqual(old, self.target.read_bytes())
