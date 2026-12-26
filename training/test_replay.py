import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from replay import FILES, unpack


class ReplayTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.archive = self.root / "sample.zip"

    def build(self, corrupt=False, extra=False):
        with zipfile.ZipFile(self.archive, "w") as archive:
            for folder, names in FILES.items():
                manifest = {}
                for name in names:
                    data = name.encode()
                    manifest[name] = hashlib.sha256(data).hexdigest()
                    archive.writestr(f"{folder}/{name}", b"" if corrupt else data)
                archive.writestr(f"{folder}/manifest.json", json.dumps(manifest))
            if extra:
                archive.writestr("../unexpected", b"")

    def test_valid(self):
        self.build()
        unpack(self.archive, self.root)
        self.assertEqual(
            (self.root / "enunciados/pilot.csv").read_bytes(), b"pilot.csv"
        )

    def test_corrupt(self):
        self.build(corrupt=True)
        with self.assertRaisesRegex(ValueError, "verificação"):
            unpack(self.archive, self.root)

    def test_extra(self):
        self.build(extra=True)
        with self.assertRaisesRegex(ValueError, "incompatível"):
            unpack(self.archive, self.root)
