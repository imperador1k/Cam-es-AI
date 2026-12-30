"""Sugestões locais com memória limitada à conversa atual."""

import re
from random import choice
from time import monotonic

from . import library
from .game_details import details
from .language import normalize, number

FUN = re.compile(
    r"(?:(?:apetece[- ]me|quero|queria|gostava de|vamos|bora) fazer "
    r"(?:algo|alguma coisa|qualquer coisa) (?:de )?(?:engracad[oa]|divertid[oa])"
    r"(?:[,?.]? (?:o que (?:tens|sugeres|recomendas)|tens (?:alguma )?ideias?))?"
    r"|(?:estou|tou) (?:sem nada para fazer|aborrecida|com seca))"
)
REQUEST = re.compile(
    r"(?:sugere(?:-me)? um jogo|recomenda(?:-me)? um jogo|escolhe um jogo|"
    r"o que (?:vamos|podemos) jogar|que jogo (?:sugeres|recomendas))"
    r"(?: para ([a-z0-9]+)(?: jogadores| pessoas)?)?"
)
FOLLOW = re.compile(r"(?:e |afinal )?para ([a-z0-9]+)(?: jogadores| pessoas)?")


class Recommendations:
    def __init__(self, clock=monotonic):
        self.clock = clock
        self.reset()

    def reset(self):
        self.until = 0
        self.players = None
        self.seen = set()
        self.last = None

    def follow_up(self, text):
        now = self.clock()
        if (
            not self.last
            or now >= self.until
            or not text.isprintable()
            or len(text) > 240
        ):
            return None
        if reply := details(self.last, normalize(text)):
            self.until = now + 60
            return reply
        return None

    def accepts(self, text):
        current = self.clock()
        if not text.isprintable() or len(text) > 240:
            self.reset()
            return False
        key = normalize(text)
        match = REQUEST.fullmatch(key)
        if current >= self.until:
            self.reset()
        if not match and self.until:
            match = FOLLOW.fullmatch(key)
            if key in {"outro", "mais", "outra sugestao", "sugere outro", "outro jogo"}:
                self.until = current + 60
                return True
        self.reset()
        if not match:
            return False
        if match[1]:
            count = number(match[1])
            if not count or count > 16:
                return False
            self.players = count
        self.until = current + 60
        return True

    def suggest(self, games):
        self.last = None
        matches = library.select(games, self.players)
        if not matches:
            return library.page(games, self.players)
        available = [game for game in matches if game not in self.seen]
        if not available:
            return {
                "status": "info",
                "local": True,
                "message": "Já sugeri todos os jogos compatíveis. Pede uma nova seleção.",
            }
        game = choice(available)
        self.last = game
        self.seen.add(game)
        group = f" para {self.players}" if self.players else ""
        return {
            "status": "info",
            "local": True,
            "message": f"Sugiro {game.title[:60]} ({game.source}){group}.",
            "choices": ["Outro jogo"] if len(available) > 1 else [],
        }
