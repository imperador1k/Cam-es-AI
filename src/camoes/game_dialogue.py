"""Consulta da biblioteca local durante uma conversa, sem abrir aplicações."""

import re
from collections import Counter

from . import library
from .game_details import LOOKUP, ORDINAL, POSITION, details, find_titles, info
from .language import normalize, number

COUNT = re.compile(
    r"(?:(?:diz[- ]me |sabes )?quantos jogos(?: (?:temos|tenho|ha|existem|tens))?"
    r"(?: (?:instalados|disponiveis|na biblioteca|no pc|no acer|ao todo|no total))?"
    r"|quantos jogos (?:instalados|disponiveis) (?:temos|tenho|ha))"
    r"(?: para ([a-z0-9]+)(?: jogadores| pessoas)?)?"
)
FILTER = re.compile(r"(?:e |afinal )?para ([a-z0-9]+)(?: jogadores| pessoas)?")
NEXT = {
    "mais",
    "mais jogos",
    "mostra mais",
    "mostra mais jogos",
    "proximos",
    "proxima pagina",
    "seguinte",
    "continua",
}
BACK = {"anteriores", "anterior", "pagina anterior", "volta atras", "volta"}
SHOW = {
    "mostra",
    "mostra-os",
    "quais",
    "quais sao",
    "quais sao eles",
    "mostra a lista",
    "primeira pagina",
}


class GameDialogue:
    def __init__(self, clock):
        self.clock = clock
        self.clear()

    def clear(self):
        self.games = None
        self.focus = None
        self.visible = []
        self.matches = None
        self.players = None
        self.start = 0
        self.until = 0

    def load(self, players=None):
        self.clear()
        self.games = library.scan()
        self.players = players
        self.start = 0
        self.until = self.clock() + 60

    def page(self):
        self.focus = None
        games = self.games if self.matches is None else self.matches
        selected = library.select(games, self.players)
        self.visible = selected[self.start : self.start + library.PAGE_SIZE]
        reply = library.page(games, self.players, self.start)
        if self.matches:
            reply["message"] = "Resultados · " + " · ".join(
                f"{i}. {game.title[:60]} ({game.source})"
                for i, game in enumerate(self.visible, 1)
            )
        return reply

    def lookup(self, query):
        if self.games is None:
            self.load()
        self.until = self.clock() + 60
        self.players = self.focus = None
        self.start = 0
        self.visible = []
        self.matches = find_titles(self.games, query)
        if not self.matches:
            self.matches = None
            return info("Não encontrei esse título na biblioteca desta conta.")
        if len(self.matches) == 1:
            self.focus = self.matches[0]
            self.visible = self.matches
            return details(self.focus)
        return self.page()

    def count(self, players):
        matches = library.select(self.games, players)
        if not matches:
            return library.page(self.games, players)
        sources = Counter(game.source for game in matches)
        total = len(matches)
        label = "1 jogo" if total == 1 else f"{total} jogos"
        detail = " · ".join(f"{name} {n}" for name, n in sorted(sources.items()))
        if players:
            label += f" para {players}"
            unknown = sum(not game.players for game in self.games)
            if unknown:
                detail += f" · Sem dados de jogadores em {unknown}."
        return {
            "status": "info",
            "local": True,
            "message": f"Encontrei {label} na biblioteca. {detail}",
            "choices": ["Mostra a lista"],
        }

    def request(self, text):
        now = self.clock()
        if now >= self.until:
            self.clear()
        if not text.isprintable() or len(text) > 240:
            self.clear()
            return None
        key = normalize(text)
        if search := LOOKUP.fullmatch(key):
            return self.lookup(search[1])
        direct = COUNT.fullmatch(key)
        active = self.games is not None
        group = FILTER.fullmatch(key) if active else None
        if direct or group:
            raw = (direct or group)[1]
            players = number(raw) if raw else None
            if raw and (not players or players > 16):
                return {
                    "status": "info",
                    "local": True,
                    "message": "Indica entre 1 e 16 jogadores.",
                }
            if not active:
                self.load(players)
            elif group or players != self.players or self.matches is not None:
                self.matches = self.focus = None
                self.visible = []
                self.players = players
                self.start = 0
            self.until = now + 60
            return self.count(players) if direct else self.page()
        if not active:
            return None
        self.until = now + 60
        if position := POSITION.fullmatch(key):
            index = ORDINAL.get(position[1]) or number(position[1])
            if index > len(self.visible):
                self.focus = None
                return info("Essa posição não está visível. Diz «mostra a lista».")
            self.focus = self.visible[index - 1]
            return details(self.focus)
        if result := details(self.focus, key):
            return result
        if key in {
            "quantos",
            "quantos sao",
            "quantos ha",
            "quantos temos",
            "e quantos sao",
        }:
            if self.matches:
                return info(f"Resultados da pesquisa · {len(self.matches)}")
            return self.count(self.players)
        if key in SHOW:
            if key == "mostra a lista":
                self.matches = None
            self.start = 0
        elif key in NEXT or key in BACK or key == "ultima pagina":
            size = (
                len(self.matches)
                if self.matches
                else len(library.select(self.games, self.players))
            )
            if not size:
                return self.page()
            step = library.PAGE_SIZE
            last = (size - 1) // step * step
            target = (
                last
                if key == "ultima pagina"
                else self.start + (step if key in NEXT else -step)
            )
            if target < 0 or target > last:
                reply = self.page()
                edge = "primeira" if target < 0 else "última"
                reply["message"] = f"Já estás na {edge} página. " + reply["message"]
                return reply
            self.start = target
        else:
            self.clear()
            return None
        return self.page()
