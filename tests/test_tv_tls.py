"""Verificação de identidade em loopback com certificados descartáveis."""

import http.server
import shutil
import ssl
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import tv_remote as remote


@unittest.skipUnless(shutil.which("openssl"), "Requer OpenSSL")
class LocalIdentity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.home = Path(temp.name)
        cls.folder = folder = cls.home / ".adega-identity-tls"
        folder.mkdir()

        def run(*args):
            subprocess.run(
                ["openssl", *args], cwd=folder, capture_output=True, check=True
            )

        run(
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-subj",
            "/CN=Test CA",
            "-addext",
            "basicConstraints=critical,CA:TRUE",
            "-addext",
            "keyUsage=critical,keyCertSign,cRLSign",
            "-keyout",
            "ca.key",
            "-out",
            "ca.pem",
        )
        run(
            "req",
            "-new",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-subj",
            "/CN=Test",
            "-keyout",
            "test.key",
            "-out",
            "test.csr",
        )
        for serial, (name, host, aki) in enumerate(
            [
                ("current", remote.HOST, "keyid:always"),
                ("legacy", remote.HOST, "none"),
                ("other", remote.HOST, "none"),
                ("wrong", "wrong.invalid", "keyid:always"),
            ],
            1,
        ):
            (folder / "ext").write_text(
                "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\n"
                "extendedKeyUsage=serverAuth\nsubjectKeyIdentifier=hash\n"
                f"subjectAltName=DNS:{host}\nauthorityKeyIdentifier={aki}\n"
            )
            run(
                "x509",
                "-req",
                "-in",
                "test.csr",
                "-CA",
                "ca.pem",
                "-CAkey",
                "ca.key",
                "-set_serial",
                str(serial),
                "-extfile",
                "ext",
                "-out",
                name + ".pem",
            )

    def serve(self, name, local=None):
        requests = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                requests.append(self.path)
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"{}")

            def log_message(self, *args):
                pass

        leaf = self.folder / "server.pem"
        leaf.unlink(missing_ok=True)
        if local:
            shutil.copyfile(self.folder / (local + ".pem"), leaf)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(self.folder / (name + ".pem"), self.folder / "test.key")
        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        server.socket = ctx.wrap_socket(server.socket, server_side=True)
        thread = threading.Thread(
            target=server.serve_forever, args=(0.02,), daemon=True
        )
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        connect = remote.socket.create_connection

        def redirect(address, timeout):
            self.assertEqual(address, ("127.0.0.1", 9443))
            return connect(server.server_address, timeout)

        with patch.object(Path, "home", return_value=self.home):
            client = remote.Client()
        client.token = "test"
        redirector = patch.object(remote.socket, "create_connection", redirect)
        redirector.start()
        self.addCleanup(redirector.stop)
        self.requests = requests
        return client

    def test_current_without_local_leaf(self):
        client = self.serve("current")
        client.call("actions", {})
        self.assertIsNone(client.pin)
        self.assertEqual(self.requests, ["/api/v2/actions"])

    def test_legacy_only_one_post(self):
        client = self.serve("legacy", "legacy")
        client.call("actions", {})
        self.assertTrue(client.pin)
        self.assertTrue(client.context.verify_flags & ssl.VERIFY_X509_STRICT)
        self.assertEqual(self.requests, ["/api/v2/actions"])

    def test_missing_leaf(self):
        client = self.serve("legacy")
        with self.assertRaisesRegex(remote.Problem, "TLS 85"):
            client.call("auth/login", {})
        self.assertEqual(self.requests, [])

    def test_other_serial_same_key(self):
        client = self.serve("legacy", "other")
        with self.assertRaises((ssl.SSLError, remote.Problem)):
            client.call("auth/login", {})
        self.assertEqual(self.requests, [])

    def test_wrong_name(self):
        client = self.serve("wrong", "wrong")
        with patch.object(client, "legacy_identity") as legacy:
            with self.assertRaises(ssl.SSLCertVerificationError) as error:
                client.call("auth/login", {})
            self.assertIn("62", remote.tls_error(error.exception))
            legacy.assert_not_called()
        self.assertEqual(self.requests, [])
