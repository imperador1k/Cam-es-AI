"""Cliente pessoal. Só um botão escolhido no terminal pode pedir controlo ao ADEGA."""

import getpass
import http.client
import json
import pwd
import socket
import ssl
import subprocess
import sys
import time
import unicodedata
import warnings
from pathlib import Path

HOST = "adega.home.arpa"
APPS = {
    "youtube": "YouTube",
    "spotify": "Spotify",
    "kodi": "Kodi",
    "radio": "Rádio",
    "steam": "Steam",
    "lutris": "Lutris",
    "retroarch": "RetroArch",
    "rtp": "RTP Play",
}
BUTTONS = {
    key: ("app.launch", {"id": key}, f"Abrir {name}") for key, name in APPS.items()
}
for delta in range(1, 11):
    for value in (delta, -delta):
        BUTTONS[f"{value:+d}"] = (
            "audio.volume",
            {"delta": value},
            f"Alterar volume em {value:+d} pontos",
        )
BUTTONS["seguinte"] = ("media.transport", {"operation": "next"}, "Faixa seguinte")
BUTTONS["anterior"] = ("media.transport", {"operation": "previous"}, "Faixa anterior")
ERRORS = {
    "INVALID_ACTION_ARGS": "Pedido recusado pelo ADEGA. Para jogos Steam, verifica a extensão de jogos ou pede «abre o lançador».",
    "SESSION_ACTIVE": "Conta já ligada. Termina a sessão anterior no ADEGA ou usa outra conta autorizada.",
    "CONTROL_BUSY": "Outro comando tem o controlo. Liberta-o primeiro.",
    "APP_ALREADY_OPEN": "A aplicação já está aberta.",
    "APP_OTHER_OPEN": "Volta ao menu do ADEGA antes de abrir outra aplicação.",
    "APP_STARTING": "O ADEGA ainda está a abrir uma aplicação.",
    "APP_BUSY": "Fecha primeiro o diálogo no ADEGA.",
    "APP_CLOSING": "A aplicação ainda está a fechar.",
    "INVALID_CREDENTIALS": "Conta ou palavra-passe incorreta.",
    "APPLICATION_UNAVAILABLE": "Aplicação indisponível no quiosque.",
    "ADAPTER_UNAVAILABLE": "O lançador da TV está indisponível.",
    "UNAUTHENTICATED": "Sessão expirada. Volta a entrar.",
}


class Problem(Exception):
    pass


def tls_error(exc):
    code = getattr(exc, "verify_code", None)
    reason = {
        9: "Certificado ainda sem validade. Verifica a data do Acer.",
        10: "Certificado expirado. Verifica a data e a renovação no ADEGA.",
        20: "Autoridade desconhecida. Confirma o ca.pem da instalação ativa.",
        21: "Cadeia de certificação incompleta.",
        62: "O certificado não identifica adega.home.arpa.",
        85: "Certificado antigo sem identificação da autoridade.",
    }.get(code, "Falha na ligação segura ao ADEGA.")
    return f"TLS {code if code is not None else '·'} · {reason}"


def tls_context(**trust):
    ctx = ssl.create_default_context(**trust)
    ctx.hostname_checks_common_name = False
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.verify_flags |= ssl.VERIFY_X509_STRICT
    return ctx


def steam_game(value):
    return (
        isinstance(value, dict)
        and set(value) == {"id", "appid", "title"}
        and value["id"] == "steam_game"
        and type(value["appid"]) is int
        and 0 < value["appid"] < 2**32
        and isinstance(value["title"], str)
        and 1 <= len(value["title"]) <= 200
        and value["title"].isprintable()
        and value["title"].strip() == value["title"]
    )


class Client:
    def __init__(self):
        folder = Path.home() / ".adega-identity-tls"
        self.ca = folder / "ca.pem"
        self.context = tls_context(cafile=str(self.ca))
        self.pin = None
        self.token = None

    def legacy_identity(self):
        # ADEGA Connect RC2. Verify the exact local leaf against the local CA
        # before using it as an explicit trust anchor for strict TLS.
        try:
            pem = self.ca.with_name("server.pem").read_text("ascii")
            der = ssl.PEM_cert_to_DER_cert(pem)
            subprocess.run(
                [
                    "openssl",
                    "verify",
                    "-trusted",
                    str(self.ca),
                    "-purpose",
                    "sslserver",
                    "-verify_hostname",
                    HOST,
                ],
                input=ssl.DER_cert_to_PEM_cert(der).encode("ascii"),
                capture_output=True,
                check=True,
                timeout=3,
            )
            ctx = tls_context(cadata=der)
            ctx.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
        except (OSError, ValueError, subprocess.SubprocessError, AttributeError):
            raise Problem(
                "TLS 85 · Não consegui validar server.pem com ca.pem. Confirma a identidade local do ADEGA e o OpenSSL."
            ) from None
        self.context, self.pin = ctx, der

    def connect(self):
        def handshake():
            with socket.create_connection(("127.0.0.1", 9443), timeout=7) as raw:
                return self.context.wrap_socket(raw, server_hostname=HOST)

        try:
            sock = handshake()
        except ssl.SSLCertVerificationError as exc:
            if getattr(exc, "verify_code", None) != 85 or self.pin is not None:
                raise
            self.legacy_identity()
            sock = handshake()
        if self.pin is not None and sock.getpeercert(binary_form=True) != self.pin:
            sock.close()
            raise Problem(
                "TLS 85 · O certificado apresentado difere do server.pem local."
            )
        return sock

    def call(self, endpoint, data=None):
        headers = {"Host": HOST + ":9443", "Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        conn = http.client.HTTPConnection("127.0.0.1", 9443, timeout=7)
        try:
            with self.connect() as transport:
                conn.sock = transport
                conn.auto_open = False
                conn.request(
                    "GET" if data is None else "POST",
                    "/api/v2/" + endpoint,
                    None if data is None else json.dumps(data),
                    headers,
                )
                response = conn.getresponse()
                body = response.read(16385)
                if len(body) > 16384:
                    raise Problem("Resposta demasiado grande.")
                if response.status == 204 and endpoint == "auth/logout":
                    return {}
                result = json.loads(body)
                if not isinstance(result, dict):
                    raise Problem("Resposta inválida.")
                if response.status != 200:
                    error = result.get("error")
                    code = error.get("code") if isinstance(error, dict) else None
                    raise Problem(
                        ERRORS.get(
                            str(code),
                            "Pedido recusado ou sem confirmação. Verifica a TV.",
                        )
                    )
                return result
        finally:
            conn.close()

    def check(self):
        health = self.call("kiosk/health")
        core = self.call("health")
        self.steam_enabled = core.get("steam_game_v1") is True
        if (
            health.get("status") != "ok"
            or health.get("target") != "adega-kiosk"
            or health.get("bridge") is not True
            or core.get("mode") != "linux-pilot"
        ):
            raise Problem("O ADEGA não confirmou o modo real e a ligação ao quiosque.")

    def login(self, account, password):
        if account not in ("admin", "owner"):
            raise Problem("Escolhe admin ou owner.")
        result = self.call(
            "auth/login",
            {"account": account, "password": password, "device_label": "Camões SSH"},
        )
        token = result.get("access_token")
        if not isinstance(token, str) or not token or not token.isprintable():
            raise Problem("Sessão inválida.")
        self.token = token
        if result.get("role") != account.upper():
            raise Problem("Perfil sem autorização.")

    def launch(self, app):
        if app not in APPS:
            raise Problem("Aplicação desconhecida.")
        return self.press(app)

    def press(self, app):
        if not self.token:
            raise Problem("Pedido sem autorização.")
        if steam_game(app):
            action, args, label = "app.launch", app.copy(), "Steam"
        elif isinstance(app, str) and app in BUTTONS:
            action, args, label = BUTTONS[app]
        else:
            raise Problem("Pedido sem autorização.")
        status = self.call("status")
        if "controller" not in status or status["controller"] is not None:
            raise Problem(ERRORS["CONTROL_BUSY"])
        lease = self.call("control/acquire", {})
        owner = lease.get("controller")
        generation = owner.get("generation") if isinstance(owner, dict) else None
        if (
            lease.get("in_control") is not True
            or type(generation) is not int
            or not 1 <= generation < 2**63
            or owner.get("role") not in ("ADMIN", "OWNER")
        ):
            raise Problem("Controlo não confirmado.")
        try:
            response = self.call(
                "actions",
                {"generation": generation, "action": action, "args": args},
            )
            if (
                response.get("status") == "accepted"
                and response.get("mode") == "linux-pilot"
                and response.get("action") == action
                and type(response.get("generation")) is int
                and response["generation"] == generation
            ):
                if action == "app.launch" and response.get("dispatch") == "launched":
                    if steam_game(app):
                        return "Pedido entregue ao processo da Steam. Confirma na TV se o jogo arrancou."
                    return f"O ADEGA iniciou o processo de {APPS[app]}. Confirma a imagem na TV."
                if (
                    action != "app.launch"
                    and response.get("dispatch") == "dispatched"
                    and response.get("executed") is True
                ):
                    return f"Enviado ao ADEGA · {label}."
            raise Problem("Ação não confirmada. Verifica a TV antes de repetir.")
        finally:
            try:
                self.call("control/release", {"generation": generation})
            except (
                Problem,
                OSError,
                http.client.HTTPException,
                ValueError,
                RecursionError,
            ):
                print("Libertação do controlo por confirmar. Verifica a sessão ADEGA.")


def select(text):
    key = "".join(
        c
        for c in unicodedata.normalize("NFD", text.casefold())
        if not unicodedata.combining(c)
    )
    for app, name in APPS.items():
        labels = {app}
        if name == "RTP Play":
            labels.add("rtp play")
        if any(
            key == verb + label
            for label in labels
            for verb in (
                "",
                "abre ",
                "abre o ",
                "abre a ",
                "abrir ",
                "abrir o ",
                "abrir a ",
            )
        ):
            return app
    return None


def probe(app, before=None):
    """Leitura opcional no systemd da conta gráfica. Nunca repetir a ação."""
    try:
        account = pwd.getpwnam("adega-kiosk")
        runtime = f"/run/user/{account.pw_uid}"
        proc = subprocess.run(
            [
                "sudo",
                "-n",
                "-Hu",
                "adega-kiosk",
                "env",
                "XDG_RUNTIME_DIR=" + runtime,
                "DBUS_SESSION_BUS_ADDRESS=unix:path=" + runtime + "/bus",
                "systemd-run",
                "--user",
                "--quiet",
                "--collect",
                "--wait",
                "--pipe",
                str(Path(account.pw_dir) / ".local/bin/camoes-sala"),
                "--observe",
            ],
            input=json.dumps({"app": app, "before": before}).encode() + b"\n",
            capture_output=True,
            check=True,
            timeout=12 if before is not None else 5,
        )
        if len(proc.stdout) > 16384:
            return {}
        data = json.loads(proc.stdout)
        return data if isinstance(data, dict) else {}
    except (KeyError, OSError, subprocess.SubprocessError, ValueError, RecursionError):
        return {}


def level(data):
    value = data.get("volume")
    return value if type(value) is int and 0 <= value <= 1000 else None


def observed(client, key, *, tv=False):
    if steam_game(key):
        print(client.press(key), flush=True)
        return
    action, args, _ = BUTTONS[key]
    app = (
        key
        if action == "app.launch"
        else "volume"
        if action == "audio.volume"
        else None
    )
    before = probe(app) if app else {}
    # Só há um envio. O cliente liberta a geração antes de observar o efeito.
    result = client.launch(key) if tv else client.press(key)
    print(result, flush=True)
    if app == "volume":
        old = level(before)
        new = level(probe(app))
        if old is not None and new is not None:
            expected = max(0, min(100, old + args["delta"]))
            print(
                f"Volume medido · {old}% → {new}%"
                + ("." if expected == new else f" · esperado {expected}%.")
            )
        else:
            print("Leitura do volume indisponível.")
    elif key in APPS:
        ids = before.get("ids")
        if not isinstance(ids, list) or not all(
            type(i) is int and 0 < i <= 0xFFFFFFFF for i in ids
        ):
            print("Sem leitura inicial das janelas. Usa ~/camoes diagnostico.")
            return
        status = probe(key, ids).get("window")
        if status == "new":
            if key in {"youtube", "radio", "rtp"}:
                print(
                    "Nova janela do Firefox detetada. A página e a reprodução ficam por confirmar."
                )
            else:
                print(f"Nova janela compatível com {APPS[key]} detetada.")
        elif status == "brief":
            print("Janela detetada numa única leitura. Verifica se ficou aberta.")
        elif status == "unknown":
            print(
                "Sem nova janela compatível em 7 s. A aplicação pode ter reutilizado uma janela ou ainda estar a abrir."
            )
        else:
            print("Observação X11 indisponível. Verifica a TV antes de repetir.")


def diagnose():
    print(
        "CAMÕES · diagnóstico de leitura · sem login, microfone ou abertura de aplicações"
    )
    ok = True
    try:
        client = Client()
        client.check()
        print(
            "Servidor · protocolo de jogos Steam ·",
            "disponível" if client.steam_enabled else "indisponível",
        )
        if client.pin:
            print("TLS 85 · Identidade antiga confirmada pelo certificado local.")
        print("ADEGA · HTTPS verificado · modo real · ligação ao quiosque disponível")
    except FileNotFoundError:
        print("Falta ~/.adega-identity-tls/ca.pem na conta SSH.")
        ok = False
    except ssl.SSLError as exc:
        print(tls_error(exc))
        ok = False
    except Problem as exc:
        print(str(exc))
        ok = False
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        print(
            "Sem resposta válida do ADEGA. Verifica adega-kiosk-core e adega-kiosk-tls."
        )
        ok = False
    data = probe("diagnostico")
    if not data:
        print(
            "Sem resposta da sessão gráfica. Verifica o painel e a sessão adega-kiosk."
        )
        return False
    print(
        "Ferramentas X11 ·",
        ", ".join(name for name in ("xprop", "wmctrl") if data.get(name) is True)
        or "nenhuma",
    )
    for field, label in (
        ("wmctrl", "Executável wmctrl"),
        ("x11", "Consulta X11"),
        ("firefox", "Firefox do ADEGA"),
    ):
        present = data.get(field) is True
        print(label, "· disponível" if present else "· indisponível")
        ok &= present
    current = level(data)
    print("Volume ·", f"{current}%" if current is not None else "leitura indisponível")
    return ok and current is not None


def prompt(client):
    print("TV · controlo real pelo ADEGA · /sair termina")
    menu = "Escolhe uma aplicação — " + ", ".join(APPS.values())
    print(menu)
    while True:
        text = input("TV › ").strip()
        if text == "/sair":
            return
        app = select(text)
        if not app:
            print(menu)
            continue
        if not client.token:
            account = input("Conta ADEGA (admin ou owner) › ").strip().lower()
            if account not in ("admin", "owner"):
                print("Conta inválida.")
                continue
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                client.login(account, getpass.getpass("Palavra-passe ADEGA › "))
        start = time.monotonic()
        answer = input(f"Abrir {APPS[app]} na TV agora? Escreve sim para confirmar › ")
        if answer.strip().casefold() != "sim" or time.monotonic() - start >= 30:
            print("Pedido cancelado ou expirado.")
            continue
        observed(client, app, tv=True)


def manual_choice(suggestion):
    if steam_game(suggestion):
        label = f"Abrir «{suggestion['title']}» na Steam"
        expected = str(suggestion["appid"])
    elif isinstance(suggestion, str) and suggestion in BUTTONS:
        label = BUTTONS[suggestion][2]
        expected = suggestion
    else:
        return None
    start = time.monotonic()
    answer = (
        input(f"{label}? Escreve {expected} em 30 s ou Enter para cancelar › ")
        .strip()
        .casefold()
    )
    if time.monotonic() - start >= 30 or answer != expected:
        return None
    return suggestion


def safe(text):
    if not isinstance(text, str):
        raise Problem("Resposta inválida.")
    return "".join(c if c.isprintable() else " " for c in text)[:1500]


def session(client, worker):
    print("CAMÕES · /testevoz · /voz · /escuta · /continuo · /limpar · /sair")
    remaining = 0
    while True:
        text = "/escuta" if remaining else input("Tu › ").strip()
        if text == "/continuo":
            print("Até 6 turnos. Diz «Camões, para de ouvir» ou usa Ctrl+C para sair.")
            remaining = 6
            text = "/escuta"
        repeating = remaining > 0
        if text == "/escuta":
            remaining = max(0, remaining - 1)
            print(
                "Microfone do Acer ativo até 30 s. Diz «Camões» e o pedido na mesma frase. Ctrl+C termina.",
                flush=True,
            )
        if text == "/sair":
            return
        if not text:
            continue
        if text == "/diagnostico":
            diagnose()
            continue
        if text == "/testevoz":
            print("Teste de 7 s. Diz «Camões, lista de comandos» no Acer agora.", flush=True)
        if text in {"/voz", "/alsa"}:
            print("Fala no Acer agora. Até sete segundos.", flush=True)
        worker.stdin.write(json.dumps(text) + "\n")
        worker.stdin.flush()
        line = worker.stdout.readline(32769)
        if not line or len(line) > 32768:
            raise Problem("Falha na ligação ao painel. Atualiza o Camões.")
        reply = json.loads(line)
        if not isinstance(reply, dict):
            raise Problem("Resposta inesperada.")
        if "heard" in reply:
            print("Ouvi › " + safe(reply["heard"]))
        print(
            ("Chat › " if reply.get("generated") else "Camões › ")
            + safe(reply.get("message"))
        )
        if repeating:
            if reply.get("listen_again") is not True or "suggestion" in reply:
                remaining = 0
            if not remaining:
                print("Modo contínuo terminado.")
        if reply.get("generated") or "suggestion" not in reply:
            continue
        selected = manual_choice(reply["suggestion"])
        if not selected:
            print("Cancelado. Nenhuma ação enviada.")
            continue
        sending = False
        try:
            client.check()
            if steam_game(selected) and not client.steam_enabled:
                print(
                    "Servidor sem extensão Steam. Nenhuma ação enviada. Podes pedir «abre o lançador»."
                )
                continue
            if not client.token:
                account = input("Conta ADEGA (admin ou owner) › ").strip().lower()
                if account not in ("admin", "owner"):
                    print("Conta inválida.")
                    continue
                with warnings.catch_warnings():
                    warnings.simplefilter("error", getpass.GetPassWarning)
                    client.login(account, getpass.getpass("Palavra-passe ADEGA › "))
            sending = True
            observed(client, selected)
        except ssl.SSLError as exc:
            print(tls_error(exc))
            print(
                "Verifica a TV antes de repetir."
                if sending
                else "Nenhuma ação enviada."
            )
        except Problem as exc:
            print(str(exc))
        except FileNotFoundError:
            print("Falta a autoridade do ADEGA em ~/.adega-identity-tls/ca.pem.")
        except (OSError, http.client.HTTPException, ValueError, RecursionError):
            print("Ligação ADEGA sem confirmação. Verifica a TV antes de repetir.")


class LazyClient(Client):
    """Permite conversar sem certificado enquanto não houver uma ação manual."""

    def __init__(self):
        self.token = None
        self.context = None

    def check(self):
        if self.context is None:
            super().__init__()
        super().check()


def integrated(client):
    account = pwd.getpwnam("adega-kiosk")
    runtime = f"/run/user/{account.pw_uid}"
    cmd = [
        "sudo",
        "-n",
        "-Hu",
        "adega-kiosk",
        "env",
        "XDG_RUNTIME_DIR=" + runtime,
        "DBUS_SESSION_BUS_ADDRESS=unix:path=" + runtime + "/bus",
        str(Path(account.pw_dir) / ".local/bin/camoes-sala"),
        "--worker",
    ]
    with subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
    ) as worker:
        try:
            session(client, worker)
        finally:
            worker.stdin.close()


def main():
    if sys.argv[1:] == ["--diagnostico"]:
        raise SystemExit(0 if diagnose() else 1)
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise SystemExit("Abre uma sessão SSH interativa.")
    client = None
    try:
        if sys.argv[1:] == ["--assistente"]:
            client = LazyClient()
            integrated(client)
        else:
            client = Client()
            client.check()
            prompt(client)
    except Problem as exc:
        raise SystemExit(str(exc)) from None
    except (KeyboardInterrupt, EOFError):
        print("Sessão terminada. Verifica a TV se havia um pedido em curso.")
    except FileNotFoundError:
        raise SystemExit(
            "Falta a autoridade local do ADEGA em ~/.adega-identity-tls/ca.pem."
        ) from None
    except ssl.SSLError as exc:
        raise SystemExit(tls_error(exc)) from None
    except (
        OSError,
        http.client.HTTPException,
        ValueError,
        RecursionError,
        getpass.GetPassWarning,
    ):
        raise SystemExit(
            "Sem confirmação. Verifica a TV e os serviços adega-kiosk-core e adega-kiosk-tls."
        ) from None
    finally:
        if client and client.token:
            try:
                client.call("auth/logout", {})
            except (
                Problem,
                OSError,
                http.client.HTTPException,
                ValueError,
                RecursionError,
            ):
                print("Saída por confirmar. Verifica a sessão na aplicação ADEGA.")


if __name__ == "__main__":
    main()
