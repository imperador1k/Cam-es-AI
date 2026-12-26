"""Contexto por sessão e validação integral antes de devolver um plano."""

import re
from dataclasses import asdict
from time import monotonic

from .catalog import Action, conflicts, valid
from .language import normalize, parse
from .patterns import clarification


class Session:
    def __init__(self, clock=monotonic, ttl: float = 60):
        self.clock = clock
        self.ttl = ttl
        self.mentioned = None
        self.expires = 0.0

    def request(self, text: str) -> dict:
        now = self.clock()
        previous = self.mentioned if now < self.expires else None
        self.mentioned = None
        if not text or len(text) > 240:
            return {"status": "rejected"}
        command = normalize(text)
        if command in ("cancela", "esquece", "afinal esquece aquilo que te pedi"):
            return {"status": "cancelled"}
        if command in ("abre o terminal", "abre terminal", "inicia o terminal"):
            return {"status": "maintenance_required"}
        if question := clarification(command):
            return {"status": "clarify", "question": question}
        if re.search(r"\b(nao|nunca|nem|se|ou|afinal|cancela|evita|exceto)\b", command):
            return {"status": "rejected"}
        if command in ("fecha isso", "agora fecha isso", "fecha essa aplicacao"):
            if not previous:
                return {"status": "clarify"}
            return {"status": "clarify", "mentioned": previous}
        parts = re.split(
            r" e (?:depois )?(?!um\b|dois\b|tres\b|quatro\b|cinco\b|seis\b|sete\b|oito\b|nove\b)",
            command,
        )
        if len(parts) > 3:
            return {"status": "rejected"}
        plan: list[Action] = []
        for part in parts:
            step = parse(part)
            if step is None or not valid(step) or conflicts(plan, step):
                return {"status": "rejected"}
            plan.append(step)
        if len(plan) == 1 and plan[0].action == "app.launch":
            self.mentioned = plan[0].args["id"]
            self.expires = now + self.ttl
        return {
            "status": "confirmation_required"
            if any(s.action == "app.close" for s in plan)
            else "simulated",
            "steps": [asdict(s) for s in plan],
        }
