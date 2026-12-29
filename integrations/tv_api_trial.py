"""Ensaio com o servidor ADEGA real, contas temporárias e um lançador simulado."""

import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch

from werkzeug.serving import make_server


def main():
    sys.path[:0] = [
        str(Path(__file__).resolve().parents[1]),
        str(Path(sys.argv[1]).resolve()),
    ]
    import socket

    from backend.core_v2.identity import IdentityService
    from backend.core_v2.kiosk_bridge import KioskAdapter, KioskAgent
    from backend.core_v2.server import create_app
    from deployment.identity_tls import init

    from scripts.install import install
    from scripts.tv_remote import Client, Problem, session

    launched = []

    def launch(action, args):
        launched.append((action, args))
        return "launched" if action == "app.launch" else "dispatched"

    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, HOME=tmp):
        root = Path(tmp)
        folder = root / ".adega-identity-tls"
        init(folder)
        db = IdentityService(root / "identity.sqlite")
        db.bootstrap("test-owner-1234", "test-admin-1234")
        path = root / "trial.sock"
        agent = KioskAgent(launch, path, os.getuid()).start()
        adapter = KioskAdapter(path, os.getuid())
        app = create_app(db, adapter)

        @app.get("/api/v2/kiosk/health")
        def bridge_health():
            adapter.preflight()
            return {"status": "ok", "target": "adega-kiosk", "bridge": True}

        server = make_server(
            "127.0.0.1",
            0,
            app,
            ssl_context=(str(folder / "server.pem"), str(folder / "server.key")),
        )
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        connect = socket.create_connection

        def redirect(address, timeout):
            assert address == ("127.0.0.1", 9443)
            return connect(("127.0.0.1", server.server_port), timeout)

        try:
            with patch("socket.create_connection", redirect):
                client = Client()
                client.check()
                client.login("admin", "test-admin-1234")
                try:
                    Client().login("admin", "test-admin-1234")
                except Problem as exc:
                    assert "já ligada" in str(exc)
                else:
                    raise AssertionError("Substituição de sessão")
                panel = install(root)
                with (
                    subprocess.Popen(
                        [panel, "--worker"],
                        stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE,
                        text=True,
                    ) as worker,
                    patch(
                        "builtins.input",
                        side_effect=[
                            "Abre o youtube",
                            "sim",
                            "Abre o youtube",
                            "youtube",
                            "Baixa o som",
                            "-5",
                            "Próxima música",
                            "seguinte",
                            "/sair",
                        ],
                    ),
                ):
                    session(client, worker)
                assert client.call("status")["controller"] is None
                client.call("auth/logout", {})
                assert launched == [
                    ("app.launch", {"id": "youtube"}),
                    ("audio.volume", {"delta": -5}),
                    ("media.transport", {"operation": "next"}),
                ]
                print(
                    "OK · TLS → conta → controlo → app.launch → socket → libertação → saída"
                )
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
            agent.close()


if __name__ == "__main__":
    main()
