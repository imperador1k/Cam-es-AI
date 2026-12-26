"""Verificação local com os dois repositórios já corrigidos e dados temporários."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import TestCase

AGENT = """
import sys,os,ast
from pathlib import Path
from types import SimpleNamespace
from backend.core_v2.kiosk_bridge import KioskAgent
from kiosk_remote import make_dispatch
from backend.core_v2.linux_adapter import APPS,LinuxAdapter
path=Path(sys.argv[1])
argv=list(APPS["camoes"])
assert argv==[str(Path.home()/".local/bin/camoes-sala"),"--shared"]
source=Path("launcher.py").read_text()
ast.parse(source)
assert "'camoes': ('CAMÕES'" in source and "'.local/bin/camoes-sala'), '--shared'" in source
window=SimpleNamespace(maintenance_requested=False,active_app=None)
def launch(button,name,cmd):
    assert cmd==argv
    window.active_app=True
    print("ok",flush=True)
window.launch=launch
def audio(argv,**options):
    assert options["shell"] is False
    if argv==["pactl","get-sink-volume","@DEFAULT_SINK@"]:
        return SimpleNamespace(returncode=0,stdout="50%")
    print(" ".join(argv),flush=True)
    return SimpleNamespace(returncode=0,stdout="")
dispatch=make_dispatch(window,{"camoes":("CAMÕES",argv)},lambda fn:fn(),LinuxAdapter(run=audio))
agent=KioskAgent(dispatch,path,os.getuid()).start()
print("ready",flush=True)
try:
    sys.stdin.readline()
finally:
    agent.close()
"""


def check(android, kiosk):
    sys.path.insert(0, str(android))
    from backend.core_v2.control import ControlManager
    from backend.core_v2.identity import ApiError, IdentityService
    from backend.core_v2.kiosk_bridge import KioskAdapter
    from backend.core_v2.remote import RemoteEngine

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from camoes.adega import Remote

    test = TestCase()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.sock"
        identity = IdentityService(Path(tmp) / "test.sqlite")
        identity.bootstrap("owner-test-1234", "admin-test-1234")
        control = ControlManager(identity)
        token = identity.login(
            {"account": "owner", "password": "owner-test-1234", "device_label": "Test"}
        )["access_token"]
        gen = control.acquire(token)["controller"]["generation"]
        engine = RemoteEngine(control, KioskAdapter(path, os.getuid()))
        payload = {"generation": gen, "action": "app.launch", "args": {"id": "camoes"}}
        with subprocess.Popen(
            [sys.executable, "-c", AGENT, str(path)],
            cwd=kiosk,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            env={**os.environ, "PYTHONPATH": str(kiosk)},
        ) as agent:
            try:
                test.assertEqual(agent.stdout.readline().strip(), "ready")
                for invalid in [
                    payload | {"generation": gen + 1},
                    payload | {"args": {"id": "camoes", "extra": "x"}},
                ]:
                    with test.assertRaises(ApiError):
                        engine.execute(token, invalid)
                result = engine.execute(token, payload)
                test.assertEqual(result["dispatch"], "launched")
                test.assertFalse(result["executed"])
                test.assertEqual(agent.stdout.readline().strip(), "ok")
                remote = Remote.bind(engine, token)
                for button, expected in [
                    ("Volume − 3", "pactl set-sink-volume @DEFAULT_SINK@ 47%"),
                    ("Volume + 3", "pactl set-sink-volume @DEFAULT_SINK@ 53%"),
                    ("Faixa seguinte", "xdotool key XF86AudioNext"),
                    ("Faixa anterior", "xdotool key XF86AudioPrev"),
                    ("Reproduzir / pausa", "xdotool key XF86AudioPlay"),
                ]:
                    test.assertIn("enviado", remote.press(button))
                    test.assertEqual(agent.stdout.readline().strip(), expected)
                control.release(token, {"generation": gen})
                control.acquire(token)
                test.assertNotIn("enviado", remote.press("Volume + 3"))
            finally:
                agent.stdin.close()
                agent.wait(timeout=5)
            test.assertEqual(agent.returncode, 0)
    print("Contrato validado com sessão temporária, socket local e janela simulada.")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
