import os
import signal
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import portable


class PortableTests(unittest.TestCase):
    def test_inherited_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            binary = root / "llama-cli"
            binary.write_text('#!/bin/sh\n[ "$PWD" = / ] && [ "$1" = --version ]\n')
            binary.chmod(0o700)
            restricted = root / "private"
            restricted.mkdir()
            previous = Path.cwd()
            try:
                os.chdir(restricted)
                restricted.chmod(0)
                portable.test(binary)
            finally:
                os.chdir(previous)
                restricted.chmod(0o700)

    @patch("scripts.portable.subprocess.run")
    def test_abort(self, run):
        run.return_value = subprocess.CompletedProcess(
            [],
            -signal.SIGABRT,
            b"",
            b"\x1b[31mPermission denied\n" + b"trace\n" * 50 + b"last line",
        )
        with self.assertRaisesRegex(
            ValueError, "SIGABRT.*Permission denied.*last line"
        ) as error:
            portable.test("/tmp/llama-cli")
        self.assertNotIn("\x1b", str(error.exception))
        self.assertLess(len(str(error.exception)), 1200)
