"""Diálogo da sala. As entradas de voz e do comando passam pela mesma sessão."""

import re
from time import monotonic

from .dialogue import CANCEL, MUSIC
from .guide import PAGES, category, help_page
from .language import normalize, number
from .learning import eligible, target
from .nearby import nearby
from .replies import render
from .session import Session
from .topics import Topics, activity_menu, menu_index


def wants_ideas(c):
    return bool(
        re.fullmatch(
            r"(?:(?:consegues|podes)(?:[- ]me)? dizer(?:[- ]me)? |diz[- ]me )?"
            r"(?:o que (?:e que )?(?:eu )?(?:posso|podemos) fazer(?: agora| hoje)?|"
            r"o que (?:sugeres|recomendas)(?: agora)?|estou (?:aborrecido|sem ideias))",
            c,
        )
    )


class Assistant:
    def __init__(self, store=None, clock=monotonic):
        self.store = store
        self.topics = Topics()
        self.clock = clock
        self.session = Session(clock=clock, feedback=store)
        self.page = "Início"
        self.last = None
        self.pending = None
        self.deadline = 0
        self.last_until = 0
        self.options = ()
        self.previous = {}

    def reset(self):
        self.options = ()
        self.pending = None
        self.previous = {}
        self.session = Session(clock=self.clock, feedback=self.store)

    def ask(self, stage, message, choices=(), data=None):
        self.pending = (stage, data)
        self.deadline = self.clock() + 60
        return {"status": "clarify", "message": message, "choices": list(choices)}

    def guide(self, page, failed=False):
        self.reset()
        self.page = page
        self.options = PAGES[page]
        self.deadline = self.clock() + 60
        message = (
            "Não percebi. Experimenta uma destas opções."
            if failed
            else "Escolhe uma opção ou diz o número."
        )
        return {
            "status": "help",
            "message": message,
            "page": page,
            "choices": list(PAGES[page]),
        }

    def correction(self, phrase, answer):
        if not self.store or not phrase or not eligible(phrase) or not target(answer):
            return {
                "status": "rejected",
                "message": "Usa uma expressão simples e um comando permitido. Nada guardado.",
            }
        return self.ask(
            "save",
            f"Guardar «{phrase}» como «{answer}» para revisão local?",
            ("Guardar correção", "Cancelar"),
            (phrase, answer),
        )

    def review(self, key=None):
        row = next(
            (
                x
                for x in self.store.rows()
                if x.state == "pending" and (key is None or x.id == key)
            ),
            None,
        )
        if not row:
            return {"status": "info", "message": "Sem correções pendentes."}
        return self.ask(
            "review",
            f"«{row.phrase}» → «{row.correction}»",
            ("Aprovar para treino", "Reservar para teste", "Cancelar"),
            row.id,
        )

    def follow(self, stage, data, text, c):
        if stage == "correct":
            return self.correction(data, text)
        if stage == "save" and c == "guardar correcao":
            key = self.store.submit(*data, consent=True)
            return self.review(key)
        if stage == "review" and c in ("aprovar para treino", "reservar para teste"):
            self.store.decide(data, "approved" if c.startswith("aprovar") else "test")
            return {
                "status": "info",
                "message": "Revisão concluída.",
                "choices": ["Rever correções", "Treinar sugestões"],
            }
        if stage == "train" and c == "ativar sugestoes":
            self.store.activate(data)
            return {"status": "info", "message": "Sugestões locais ativadas."}
        if stage == "app" and c in MUSIC:
            return self.ask(
                "volume",
                "Qual é o volume habitual?",
                ("20%", "35%", "50%", "Cancelar"),
                c,
            )
        if stage == "volume":
            level = number(re.sub(r"(?: ?%| por cento)$", "", c))
            if level is not None and 0 <= level <= 100:
                return self.ask(
                    "preference",
                    f"Guardar {MUSIC[data]} com volume a {level}% neste computador?",
                    ("Guardar preferência", "Cancelar"),
                    (data, level),
                )
        if stage == "preference" and c == "guardar preferencia":
            self.store.set_favourite(*data)
            return {
                "status": "info",
                "message": "Preferência guardada neste computador.",
            }
        if stage == "usual":
            m = re.fullmatch(
                r"sim(?:,? mas (?:hoje )?(?:mete|poe|deixa)(?: o volume)? (?:nos|a|em) (.+))?",
                c,
            )
            if m and self.store.favourite() == data:
                app, level = data
                if m[1]:
                    level = number(re.sub(r"(?: ?%| por cento)$", "", m[1]))
                if level is not None and 0 <= level <= 100:
                    return self.session.request(f"abre {app} e mete o volume a {level}")
        return {"status": "rejected", "message": "Resposta inválida. Pedido anulado."}

    def request(self, text, *, voice=False):
        if voice and normalize(text) in {
            "guardar correcao",
            "aprovar para treino",
            "reservar para teste",
            "ativar sugestoes",
            "guardar preferencia",
            "rever correcoes",
        }:
            return {
                "status": "info",
                "message": "Usa o comando no ecrã. " + self.previous.get("message", ""),
                "choices": self.previous.get("choices", []),
            }
        try:
            reply = self._request(text, voice)
            if "question" in reply:
                options = {
                    "music": ["Spotify", "YouTube", "Rádio"],
                    "level": list(self.session.question_choices)
                    or ["20%", "35%", "50%"],
                    "target": ["Kodi", "Spotify", "YouTube"],
                }
                reply["choices"] = options.get(self.session.question_kind, ["Sim"]) + [
                    "Cancelar"
                ]
            self.previous = reply
            return reply
        except ValueError as exc:
            self.reset()
            return {"status": "rejected", "message": str(exc)}

    def _request(self, text, voice):
        now = self.clock()
        pending = self.pending if now < self.deadline else None
        self.pending = None
        if not text.strip() or len(text) > 240 or not text.isprintable():
            self.reset()
            return {"status": "rejected"}
        c = normalize(text)
        if answer := self.topics.respond(c):
            self.reset()
            self.last = None
            return {"status": "info", "message": answer, "restart": True}
        if c in CANCEL or c == "cancelar":
            self.reset()
            self.last = None
            return {"status": "cancelled"}
        options, self.options = self.options, ()
        if options and now < self.deadline:
            index = number(c.removeprefix("opcao "))
            if self.previous.get("activity") or self.previous.get("ideas"):
                index = index or menu_index(c, options)
            if self.previous.get("ideas"):
                for position, (_, aliases) in enumerate(
                    self.topics.choices().values(), 1
                ):
                    if c in aliases:
                        index = position
                        break
            if index and index <= len(options):
                text = options[index - 1]
                c = normalize(text)
                if voice and c == "rever correcoes":
                    return self.guide("Pessoal")
        if menu := activity_menu(c):
            question, choices = menu
            guide = self.guide("Início")
            self.options = choices
            guide.update(
                status="clarify", message=question, choices=list(choices), activity=True
            )
            return guide
        if wants_ideas(c):
            guide = self.guide("Início")
            self.options = tuple(item[0] for item in self.topics.choices().values())
            guide.update(
                message="Podes escolher uma destas opções ou fazer outra pergunta.",
                choices=list(self.options),
                ideas=True,
            )
            return guide
        if page := help_page(c):
            return self.guide(page)
        correct = c in (
            "corrige",
            "corrigir",
            "corrige o ultimo pedido",
            "nao foi isso",
        )
        if pending and not correct:
            return self.follow(*pending, text, c)
        if self.store:
            if correct:
                self.reset()
                if not self.last or now >= self.last_until or not eligible(self.last):
                    return {
                        "status": "info",
                        "message": "Repete primeiro a frase que queres corrigir.",
                    }
                self.options = tuple(x for x in PAGES[self.page] if target(x)) or (
                    "Abre o Spotify",
                    "Baixa o volume",
                )
                return self.ask(
                    "correct",
                    "Qual era o comando pretendido?",
                    self.options,
                    data=self.last,
                )
            if c == "rever correcoes":
                self.reset()
                return self.review()
            if c == "treinar sugestoes":
                self.reset()
                report = self.store.compare()
                if not report["allowed"] or not report["changed"]:
                    return {
                        "status": "info",
                        "message": "Sem alterações ou com regressão. Versão mantida.",
                    }
                message = f"Exemplos de treino — {report['size']}. "
                message += (
                    f"Acertos de {report['old'][0]} para {report['new'][0]} em {report['tests']}."
                    if report["tests"]
                    else "Sem avaliação."
                )
                return self.ask(
                    "train",
                    message + " Ativar?",
                    ("Ativar sugestões", "Cancelar"),
                    report,
                )
            if c in ("define o habitual", "configura o habitual"):
                self.reset()
                return self.ask(
                    "app",
                    "Que aplicação preferes?",
                    ("Spotify", "YouTube", "Rádio", "Cancelar"),
                )
            if c in ("mete o habitual", "poe o habitual", "o habitual"):
                self.reset()
                fav = self.store.favourite()
                if not fav:
                    return self.ask(
                        "app",
                        "Ainda não há preferência. Que aplicação queres guardar?",
                        ("Spotify", "YouTube", "Rádio", "Cancelar"),
                    )
                return self.ask(
                    "usual",
                    f"Abrir {MUSIC[fav[0]]} e definir o volume para {fav[1]}%?",
                    ("Sim", "Cancelar"),
                    fav,
                )
        self.last = text
        self.last_until = now + 60
        reply = self.session.request(text)
        if reply["status"] == "rejected":
            guide = self.guide(category(text), True)
            if matches := nearby(text):
                self.options = tuple(matches) + ("Cancelar",)
                guide.update(
                    message="Querias dizer isto? Escolhe uma opção ou cancela.",
                    choices=list(self.options),
                )
            else:
                guide["unmatched"] = True
            return guide
        return reply


def message(reply):
    return reply.get("message") or render(reply)
