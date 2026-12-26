"""Máquina de estados local. Confirmar só permite devolver uma simulação."""

import re
from dataclasses import asdict
from time import monotonic

from .catalog import ALIASES
from .dialogue import CANCEL, Pending, confirmation, music_choice, prompt
from .intent import Intent, plan
from .language import normalize, number, parse

SEPARATOR = re.compile(
    r" e (?:depois )?(?!um\b|dois\b|tres\b|quatro\b|cinco\b|seis\b|sete\b|oito\b|nove\b)"
)


class Session:
    def __init__(self, clock=monotonic, ttl: float = 60):
        self.clock = clock
        self.ttl = ttl
        self.mentioned = None
        self.expires = 0.0
        self._pending: Pending | None = None

    def _ask(self, pending: Pending, now: float) -> dict:
        self._pending = pending
        self.expires = now + self.ttl
        return {
            "status": "confirmation_required"
            if pending.kind in ("music_confirm", "close")
            else "clarify",
            "question": pending.question,
        }

    def _finish(
        self, intents: tuple[Intent, ...], now: float, confirmed: bool = False
    ) -> dict:
        steps = plan(intents)
        if not steps:
            return {"status": "rejected"}
        if not confirmed and any(s.action == "app.close" for s in steps):
            reply = self._ask(
                Pending(
                    "close", "Confirmas a simulação deste plano de fecho?", intents
                ),
                now,
            )
        else:
            reply = {"status": "simulated"}
            apps = [s.args["id"] for s in steps if s.action == "app.launch"]
            if len(apps) == 1:
                self.mentioned = apps[0]
                self.expires = now + self.ttl
        reply["steps"] = [asdict(s) for s in steps]
        return reply

    def request(self, text: str) -> dict:
        now = self.clock()
        previous = self.mentioned if now < self.expires else None
        pending = self._pending if now < self.expires else None
        self.mentioned = self._pending = None
        if not text or len(text) > 240:
            return {"status": "rejected"}
        command = normalize(text)
        if command in CANCEL:
            return {"status": "cancelled"}
        if command in ("abre o terminal", "abre terminal", "inicia o terminal"):
            return {"status": "maintenance_required"}
        if pending:
            if pending.kind in ("music", "music_confirm") and (
                choice := music_choice(command)
            ):
                return self._ask(choice, now)
            if pending.kind == "target":
                app = ALIASES.get(re.sub(r"^(?:o|a) ", "", command))
                if app:
                    return self._finish(
                        (Intent("close_app", {"application": app}),), now
                    )
            if pending.kind == "level":
                value = number(re.sub(r"(?: ?%| por cento)$", "", command))
                if value is not None:
                    return self._finish((Intent("set_volume", {"level": value}),), now)
            if answer := confirmation(command, pending):
                return self._finish(answer, now, confirmed=True)
        if question := prompt(command):
            return self._ask(question, now)
        if re.search(r"\b(nao|nunca|nem|se|ou|afinal|cancela|evita|exceto)\b", command):
            return {"status": "rejected"}
        if command in ("fecha isso", "agora fecha isso", "fecha essa aplicacao"):
            if not previous:
                return self._ask(Pending("target", "Que aplicação queres fechar?"), now)
            reply = self._ask(
                Pending(
                    "close",
                    f"Confirmas o fecho de {previous}?",
                    (Intent("close_app", {"application": previous}),),
                ),
                now,
            )
            return {**reply, "mentioned": previous}
        intents = []
        for part in SEPARATOR.split(command):
            intent = parse(part)
            if not intent:
                return {"status": "rejected"}
            intents.append(intent)
        return self._finish(tuple(intents), now)
