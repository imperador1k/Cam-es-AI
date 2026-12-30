"""Respostas curtas e temas recusados nesta conversa, sem persistência."""

import re

IDEAS = {
    "vídeos": ("Abre o YouTube", ("ver", "ver um video", "videos")),
    "música": ("Quero ouvir música", ("ouvir", "ouvir musica", "musica")),
    "jogos": ("Mostra os jogos", ("jogar", "jogos")),
    "estado": ("Mostra a RAM", ("ram",)),
}
DECLINE = re.compile(
    r"(?:(?:eu )?nao (?:quero|me apetece)(?: mais)?|agora nao quero|nada de|sem) "
    r"(?:(?:ouvir|ver) )?(musica|musicas|videos?|jogos?|jogar)(?: agora| hoje)?"
)


class Topics:
    def __init__(self):
        self.skipped = set()

    def respond(self, key):
        key = key.rstrip("!?.")
        if re.fullmatch(
            r"(?:ola|oi|boas|bom dia|boa tarde|boa noite)(?:,? camoes)?", key
        ):
            return "Olá! Em que te posso ajudar?"
        if match := DECLINE.fullmatch(key):
            word = match[1]
            topic = (
                "música"
                if word.startswith("musica")
                else "vídeos"
                if word.startswith("video")
                else "jogos"
            )
            self.skipped.add(topic)
            return "Está bem, deixamos esse assunto de lado."
        if key in {
            "nenhuma",
            "nenhum",
            "nada",
            "nenhuma dessas",
            "nenhuma das opcoes",
            "nada disso",
            "muda de assunto",
            "vamos mudar de assunto",
        }:
            return "Combinado. Fico por aqui."
        return None

    def choices(self):
        return {
            topic: choice
            for topic, choice in IDEAS.items()
            if topic not in self.skipped
        }


ACTIVITIES = (
    (
        re.compile(r"ouvir (?:musica|algo|qualquer coisa|alguma coisa)"),
        "Onde queres ouvir?",
        ("Abre o Spotify", "Abre o YouTube", "Abre a rádio"),
    ),
    (
        re.compile(
            r"ver (?:um video|(?:uns )?videos|algo|qualquer coisa|alguma coisa|tv|televisao)"
        ),
        "Onde queres ver?",
        ("Abre o YouTube", "Abre a RTP Play", "Abre o Kodi"),
    ),
    (
        re.compile(r"jogar(?: (?:um jogo|algo|qualquer coisa|alguma coisa))?"),
        "Queres ver os jogos instalados ou abrir um lançador?",
        ("Mostra os jogos", "Abre a Steam", "Abre o Lutris", "Abre o RetroArch"),
    ),
)
WISH = re.compile(
    r"(?:apetece[- ]me|gostava de|quero|queria|estou com vontade de|estamos com vontade de|vamos|bora) (.+)"
)
ORDINALS = ("primeira", "segunda", "terceira", "quarta")


def activity_menu(key):
    if match := WISH.fullmatch(key):
        for pattern, question, options in ACTIVITIES:
            if pattern.fullmatch(match[1]):
                return question, options
    return None


def menu_index(key, options):
    """Só as opções apresentadas podem ser escolhidas por nome ou posição."""
    from .language import normalize

    for index, (option, ordinal) in enumerate(zip(options, ORDINALS), 1):
        name = normalize(option)
        short = re.sub(r"^abre [oa] ", "", name)
        if key in (
            ordinal,
            "a " + ordinal,
            "a " + ordinal + " opcao",
            ordinal + " opcao",
            short,
        ):
            return index
    return None
