"""Ensaio com o servidor ADEGA real, contas temporárias e um lançador simulado."""

import json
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

    steam = os.environ.get("ADEGA_TEST_STEAM") == "1"
    agent_type = KioskAgent
    if steam:
        sys.path.insert(0, str(Path(sys.argv[2]).resolve()))
        from adega_ui.game_agent import GameAgent

        agent_type = GameAgent
    game = {"id": "steam_game", "appid": 123, "title": "Example"}
    launched = []
    windows = []

    def launch(action, args):
        launched.append((action, args))
        if action == "app.launch" and os.environ.get("ADEGA_TEST_XVFB") == "1":
            windows.append(
                subprocess.Popen(
                    [
                        sys.executable,
                        "-c",
                        'import tkinter as tk; w=tk.Tk(className="Firefox"); w.title("private"); w.after(12000,w.destroy); w.mainloop()',
                    ]
                )
            )

        return "launched" if action == "app.launch" else "dispatched"

    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, HOME=tmp):
        root = Path(tmp)
        if steam:
            apps = root / ".local/share/Steam/steamapps"
            (apps / "common/Example").mkdir(parents=True)
            (apps / "appmanifest_123.acf").write_text(
                '"appid" "123"\n"name" "Example"\n"StateFlags" "4"\n"installdir" "Example"\n'
            )
        folder = root / ".adega-identity-tls"
        init(folder)
        db = IdentityService(root / "identity.sqlite")
        db.bootstrap("test-owner-1234", "test-admin-1234")
        path = root / "trial.sock"
        agent = agent_type(launch, path, os.getuid()).start()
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
                assert client.steam_enabled == steam
                client.login("admin", "test-admin-1234")
                try:
                    Client().login("admin", "test-admin-1234")
                except Problem as exc:
                    assert "já ligada" in str(exc)
                else:
                    raise AssertionError("Substituição de sessão")
                panel = install(root)
                if os.environ.get("ADEGA_TEST_XVFB") == "1":
                    import tkinter as tk

                    menu = tk.Tk(className="Adega")
                    menu.update()

                def local_probe(app, before=None):
                    if app == "volume":
                        return {
                            "volume": 20
                            if any(a == "audio.volume" for a, _ in launched)
                            else 25
                        }
                    if os.environ.get("ADEGA_TEST_XVFB") != "1":
                        return {}
                    result = subprocess.run(
                        [panel, "--observe"],
                        input=json.dumps({"app": app, "before": before}),
                        text=True,
                        capture_output=True,
                        timeout=12,
                        check=True,
                    )
                    assert "private" not in result.stdout
                    reply = json.loads(result.stdout)
                    if before is not None:
                        assert reply == {"window": "new"}, reply
                    else:
                        assert "ids" in reply
                    return reply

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
                            *(
                                [
                                    "Temos o Example?",
                                    "abre esse",
                                    "sim",
                                    "abre esse",
                                    "123",
                                ]
                                if steam
                                else []
                            ),
                            "/sair",
                        ],
                    ),
                    patch("scripts.tv_remote.probe", local_probe),
                ):
                    session(client, worker)
                assert client.call("status")["controller"] is None
                client.call("auth/logout", {})
                assert launched == [
                    ("app.launch", {"id": "youtube"}),
                    ("audio.volume", {"delta": -5}),
                    ("media.transport", {"operation": "next"}),
                    *([("app.launch", game)] if steam else []),
                ]
                print(
                    "OK · TLS → conta → controlo → app.launch → socket → libertação → saída"
                )
        finally:
            if "menu" in locals():
                menu.destroy()
            server.shutdown()
            server.server_close()
            thread.join()
            agent.close()
            for window in windows:
                if window.poll() is None:
                    window.terminate()
                window.wait(timeout=3)


if __name__ == "__main__":
    main()
