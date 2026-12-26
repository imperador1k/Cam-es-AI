"""Gramática conservadora para ações completas e números entre zero e cem."""

import re
import unicodedata

from .catalog import ALIASES
from .intent import Intent
from .patterns import match_family

UNITS = [
    "zero",
    "um",
    "dois",
    "tres",
    "quatro",
    "cinco",
    "seis",
    "sete",
    "oito",
    "nove",
    "dez",
    "onze",
    "doze",
    "treze",
    "catorze",
    "quinze",
    "dezasseis",
    "dezassete",
    "dezoito",
    "dezanove",
]
NUMBERS = {word: i for i, word in enumerate(UNITS)}
NUMBERS.update(uma=1, duas=2, cem=100, quatorze=14)
for i, ten in enumerate(
    [
        "vinte",
        "trinta",
        "quarenta",
        "cinquenta",
        "sessenta",
        "setenta",
        "oitenta",
        "noventa",
    ],
    2,
):
    NUMBERS[ten] = i * 10
    for j in range(1, 10):
        NUMBERS[f"{ten} e {UNITS[j]}"] = i * 10 + j


def number(text: str) -> int | None:
    if re.fullmatch("[0-9]{1,3}", text):
        return int(text)
    return NUMBERS.get(text)


def normalize(text: str) -> str:
    # Preservar sinais e separadores numéricos mesmo nos planos compostos.
    folded = unicodedata.normalize("NFD", text.casefold())
    clean = " ".join("".join(c for c in folded if not unicodedata.combining(c)).split())
    clean = re.sub(r"^(?:o |ola |ei )?camoes,? ", "", clean)
    # Só remover fórmulas completas. Um «se» condicional continua a bloquear o plano.
    clean = re.sub(
        r"^(?:se faz favor|por favor|por gentileza|se (?:for possivel|puder ser|nao (?:te importas|for incomodo))|quando (?:puderes|tiveres um instante|der)),? ",
        "",
        clean,
    )
    return re.sub(r"(?:,? por favor)?[.!?]?$", "", clean).strip()


INFINITIVES = {
    "abrir": "abre",
    "iniciar": "inicia",
    "aumentar": "aumenta",
    "baixar": "baixa",
    "reduzir": "reduz",
    "subir": "sobe",
    "silenciar": "silencia",
    "retomar": "retoma",
    "pausar": "pausa",
}
PHRASES = {
    "mute": (
        "poe isto sem som",
        "tira o som",
        "silencia",
        "corta o som",
        "desativa o audio",
    ),
    "unmute": (
        "sai do silencio",
        "repoe o som",
        "volta a dar som",
        "ativa o som",
    ),
    "storage": (
        "quanto espaco ainda tenho no computador",
        "quanto espaco livre tenho",
        "mostra o espaco livre",
    ),
    "temperature": (
        "que temperatura tem o processador",
        "mostra a temperatura",
        "qual a temperatura do processador",
    ),
    "memory": ("quanta memoria tenho", "mostra a ram", "ver memoria disponivel"),
    "home": ("volta ao menu", "volta ao inicio", "regressa ao menu"),
    "find_games": ("lista os jogos", "mostra os jogos", "lista os jogos instalados"),
    "pause": ("pausa", "pausa a musica", "pausa o video"),
    "resume": ("continua a musica", "retoma", "retoma a musica"),
}
EXACT = {phrase: Intent(key) for key, phrases in PHRASES.items() for phrase in phrases}
for phrase, op in [
    ("proxima musica", "next"),
    ("musica anterior", "previous"),
    ("play pause", "play_pause"),
]:
    EXACT[phrase] = Intent("transport", {"direction": op})


def parse(text: str) -> Intent | None:
    text = re.sub(
        r"^(?:faz o favor de|consegues|podes|queria|quero) (?:lancar|iniciar|abrir) ",
        "abre ",
        text,
    )
    text = re.sub(
        r"^(?:arranca (?:ai )?com|entra (?:na|no)|vamos (?:ao|a)|(?:bora|vamos)(?: la)? (?:abrir|iniciar|correr|arrancar com)) ",
        "abre ",
        text,
    )
    if m := re.fullmatch(
        r"(?:poe|mete|liga|quero ouvir|apetece-me ouvir musica (?:no|na)) (?:a |o )?(.+?)(?: a tocar| a dar)?",
        text,
    ):
        app = ALIASES.get(m[1])
        if app in ("spotify", "youtube", "radio"):
            return Intent("open_app", {"application": app})
    if m := re.fullmatch(
        r"(mais|menos) (.+?) pontos? (?:de |no )?(?:som|volume|audio)", text
    ):
        amount = number(m[2])
        if amount is not None:
            return Intent(
                "change_volume", {"points": amount if m[1] == "mais" else -amount}
            )
    if re.fullmatch(r"(?:som|volume|audio) (?:a|nos|em) .+", text):
        text = "mete " + text
    text = re.sub(r" para mim$", "", text)
    text = re.sub(
        r"^(?:importas-te de|da para|sera que podes|podias|consegues|podes) (abrir|iniciar|aumentar|baixar|reduzir|subir|silenciar|retomar|pausar)\b",
        lambda m: INFINITIVES[m[1]],
        text,
    )
    if text in EXACT:
        step = EXACT[text]
        return Intent(step.name, step.entities.copy())
    if (
        m := re.fullmatch(
            r"(abre|abre-me|inicia|lanca|podes abrir|quero abrir|fecha) (?:o |a )?(.+)",
            text,
        )
    ) and (app := ALIASES.get(m[2])):
        return Intent(
            "close_app" if m[1] == "fecha" else "open_app", {"application": app}
        )
    if m := re.fullmatch(
        r"(?:mostra-me|mostra|lista) (?:os )?jogos para (.+) (?:pessoas|jogadores)",
        text,
    ):
        return Intent("find_games", {"players": number(m[1])})
    if m := re.fullmatch(
        r"(?:mete|poe|define|ajusta|coloca|deixa|quero) (?:o |a )?(?:som|volume|musica|audio) (?:a|nos|para|em) (.+?)(?: ?%| por cento)?",
        text,
    ):
        return Intent("set_volume", {"level": number(m[1])})
    if m := re.fullmatch(
        r"(sobe|aumenta|baixa|reduz|desce) (?:la )?(?:um bocadinho )?(?:o )?(?:som|volume|audio)(?: (?:em )?(.+?)(?: pontos?)?)?",
        text,
    ):
        amount = number(m[2]) if m[2] else 5
        if amount is not None and amount >= 0:
            return Intent(
                "change_volume",
                {"points": amount if m[1] in ("sobe", "aumenta") else -amount},
            )
    return match_family(text)
