"""Perguntas de leitura sobre um título conhecido da biblioteca."""

import re
import unicodedata

from .language import NUMBERS, number

LOOKUP = re.compile(
    r"(?:temos (?:o jogo |o |a )|tenho o jogo |procura (?:o jogo |na biblioteca )|"
    r"pesquisa (?:o jogo |na biblioteca )|onde esta o jogo )(.+?)"
    r"(?: instalado| na biblioteca)?"
)
POSITION = re.compile(
    r"(?:e |mostra |fala-me d|detalhes d)?(?:o )?(primeiro|segundo|terceiro|[1-3])(?: jogo)?"
)
ORDINAL = {"primeiro": 1, "segundo": 2, "terceiro": 3}
GROUP = re.compile(
    r"(?:e )?(?:da para(?: jogar)?|podemos jogar|funciona com|suporta|da para jogar com)"
    r" (?:a |em )?([0-9]+|" + "|".join(NUMBERS) + r")(?: jogadores| pessoas)?"
)
DETAILS = {
    "quantos jogadores",
    "quantos jogadores suporta",
    "para quantos jogadores",
    "quantas pessoas podem jogar",
    "da para quantos",
    "da para quantos jogadores",
    "em que plataforma",
    "onde esta instalado",
    "onde esta",
    "qual e a plataforma",
    "mais detalhes",
    "detalhes",
}


def info(message):
    return {"status": "info", "local": True, "message": message}


def title_key(text):
    folded = unicodedata.normalize("NFD", text.casefold())
    return "".join(char for char in folded if char.isalnum())


def find_titles(games, query):
    wanted = title_key(query)
    if not wanted:
        return []
    exact, partial = [], []
    for game in games:
        name = title_key(game.title)
        if name == wanted:
            exact.append(game)
        elif len(wanted) >= 3 and wanted in name:
            partial.append(game)
    return exact or partial


def details(game, key="detalhes"):
    group = GROUP.fullmatch(key)
    if not group and key not in DETAILS:
        return None
    if game is None:
        return info("Escolhe um jogo da lista ou diz o nome do jogo que procuras.")
    label = f"{game.title} ({game.source})"
    players = game.players
    if not players:
        return info(f"{label} · Não tenho dados sobre o número de jogadores locais.")
    if group:
        count = number(group[1])
        if not count or count > 16:
            return info("Indica entre 1 e 16 jogadores.")
        answer = "Sim" if count in players else "Não"
        return info(
            f"{answer}, segundo os dados locais de {label}. Jogadores locais · "
            + ", ".join(map(str, players))
        )
    return info(f"{label} · Jogadores locais · " + ", ".join(map(str, players)))
