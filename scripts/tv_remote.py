"""Comando pessoal do ADEGA. Não recebe planos, transcrições nem argumentos do painel."""

import getpass
import http.client
import json
import socket
import ssl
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
ERRORS = {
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


class Client:
    def __init__(self):
        folder = Path.home() / ".adega-identity-tls"
        self.context = ssl.create_default_context(cafile=str(folder / "ca.pem"))
        self.context.hostname_checks_common_name = False
        self.context.minimum_version = ssl.TLSVersion.TLSv1_2
        self.token = None

    def call(self, endpoint, data=None):
        headers = {"Host": HOST + ":9443", "Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        conn = http.client.HTTPConnection("127.0.0.1", 9443, timeout=7)
        try:
            with socket.create_connection(("127.0.0.1", 9443), timeout=7) as raw:
                conn.sock = self.context.wrap_socket(raw, server_hostname=HOST)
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
        if (
            health.get("status") != "ok"
            or health.get("target") != "adega-kiosk"
            or health.get("bridge") is not True
            or self.call("health").get("mode") != "linux-pilot"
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
        if app not in APPS or not self.token:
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
                {"generation": generation, "action": "app.launch", "args": {"id": app}},
            )
            if (
                response.get("status") == "accepted"
                and response.get("mode") == "linux-pilot"
                and response.get("action") == "app.launch"
                and type(response.get("generation")) is int
                and response["generation"] == generation
                and response.get("dispatch") == "launched"
            ):
                return f"O ADEGA iniciou o processo de {APPS[app]}. Confirma a imagem na TV."
            raise Problem("Abertura não confirmada. Verifica a TV antes de repetir.")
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
        print(client.launch(app))


def main():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise SystemExit("Abre uma sessão SSH interativa.")
    client = None
    try:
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
    except ssl.SSLError:
        raise SystemExit(
            "Certificado do ADEGA inválido. Verifica a identidade TLS do Acer."
        ) from None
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
