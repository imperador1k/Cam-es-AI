"""Formas de sala em português europeu. Só aceita pedidos completos."""

import re

from .catalog import ALIASES
from .intent import Intent
from .quantities import level, number


def change(direction, quantity):
    amount = 5 if quantity in ("um pouco", "um bocadinho") else number(quantity)
    if amount is None:
        return None
    return Intent(
        "change_volume",
        {"points": amount if direction in ("mais", "sobe", "aumenta") else -amount},
    )


def follow_up(topic, text):
    if topic in ("audio.volume", "audio.set"):
        if m := re.fullmatch(
            r"(mais|menos|(?:sobe|aumenta|baixa|reduz) mais) (.+?)(?: pontos?)?", text
        ):
            return change(m[1].split()[0], m[2])
        if m := re.fullmatch(
            r"(?:afinal|antes),? (?:mete |poe |deixa )?(?:a|nos|em) (.+)", text
        ):
            return Intent("set_volume", {"level": level(m[1])})
    if topic == "games.list" and (
        m := re.fullmatch(
            r"(?:e |antes |afinal )?para (.+?)(?: pessoas| jogadores)?", text
        )
    ):
        return Intent("find_games", {"players": number(m[1])})
    return None


def request(text):
    if m := re.fullmatch(
        r"(?:define|ajusta|deixa|passa) (?:o nivel (?:do som|de audio)|o volume) (?:em|nos|para(?: os)?) (.+)",
        text,
    ):
        return Intent("set_volume", {"level": level(m[1])})
    if m := re.fullmatch(r"ajusta para (.+) o (?:volume|som)", text):
        return Intent("set_volume", {"level": level(m[1])})
    if text in ("da mais volume a musica", "sobe mais o volume"):
        return change("mais", "um pouco")
    if text in ("poe a musica mais baixa", "menos volume na televisao"):
        return change("menos", "um pouco")
    launchers = (
        r"(?:(?:queria|quero|vamos) entrar (?:no|na)|faz arrancar|entra na aplicacao|queria que (?:iniciasses|abrisses)|vamos la para|abrias) (?:a |o |a loja )?(.+)",
        r"(?:poe|mete) (?:o |a )?(.+) em funcionamento",
        r"sintoniza (?:a )?(radio)",
        (
            r"(?:leva-me (?:ao|a)|(?:quero|queria|gostava de) (?:usar|ir ao|ir a)|"
            r"(?:podes|podias|consegues) arrancar com|abre (?:a aplicacao|a app) (?:do|da)|"
            r"(?:poe|mete) (?:la|ai)) (?:a |o )?(.+?)(?: a dar| a tocar| a funcionar)?"
        ),
        r"(?:poe|mete) (?:o |a )?(.+) a funcionar",
    )
    for pattern in launchers:
        if (m := re.fullmatch(pattern, text)) and (app := ALIASES.get(m[1])):
            return Intent("open_app", {"application": app})
    if m := re.fullmatch(
        r"(?:da(?:-lhe)? )?(mais|menos) (.+?)(?: pontos?)? (?:de|no|ao) (?:som|volume|audio)",
        text,
    ):
        return change(m[1], m[2])
    if m := re.fullmatch(r"tira(?:-lhe)? (.+?) pontos? ao (?:som|volume|audio)", text):
        return change("menos", m[1])
    if m := re.fullmatch(r"que jogos tenho para jogar com (.+?) amig[oa]s?", text):
        friends = number(m[1])
        if friends and 1 <= friends <= 15:
            return Intent("find_games", {"players": friends + 1})
    if m := re.fullmatch(
        r"(?:ha jogos para|que jogos (?:da para jogar|temos) (?:a|para)|mostra(?:-me)? jogos para) (.+?)(?: pessoas| jogadores)?",
        text,
    ):
        return Intent("find_games", {"players": number(m[1])})
    if m := re.fullmatch(
        r"somos (.+?),? (?:o que podemos jogar|mostra(?:-me)? os jogos(?: disponiveis)?|que jogos ha)",
        text,
    ):
        return Intent("find_games", {"players": number(m[1])})
    return None
