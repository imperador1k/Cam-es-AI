"""Perguntas pendentes de um só uso e interpretação de respostas curtas."""

import re
from dataclasses import dataclass

from .catalog import ALIASES
from .intent import Intent
from .language import parse
from .quantities import number

MUSIC = {"spotify": "Spotify", "youtube": "YouTube", "radio": "rádio"}
YES = re.compile(r"(?:sim|confirmo|pode ser|forca)(?:,? e (?:depois )?(.+))?")
CANCEL = {
    "nao",
    "nao obrigado",
    "nao, obrigado",
    "cancela",
    "esquece",
    "afinal nao",
    "afinal esquece",
    "afinal esquece aquilo que te pedi",
    "deixa estar",
}


@dataclass(frozen=True)
class Pending:
    kind: str
    question: str
    intents: tuple[Intent, ...] = ()
    choices: tuple[str, ...] = ()


def prompt(text: str) -> Pending | None:
    if match := re.fullmatch(
        r"(?:mete|poe|define|ajusta|deixa) (?:o )?(?:som|volume) (?:nos|a|em|para) ([a-z0-9]+) e (?:tal|poucos)(?: por cento)?",
        text,
    ):
        base = number(match[1])
        if base is not None and 20 <= base <= 90 and base % 10 == 0:
            return Pending(
                "level",
                "Que volume exato queres? Escolhe uma opção ou diz a percentagem.",
                choices=tuple(f"{base + i}%" for i in (1, 3, 5)),
            )
    if re.fullmatch(
        r"(?:epa,? )?(?:isto|o som|o volume) esta (?:demasiado|muito) alto", text
    ):
        return Pending(
            "confirm",
            "Queres baixar o volume em cinco pontos?",
            (Intent("change_volume", {"points": -5}),),
        )
    if re.fullmatch(
        r"quase (?:que )?nao se ouve nada|mal se ouve|(?:isto|o som) esta muito baixo",
        text,
    ):
        return Pending(
            "confirm",
            "Queres aumentar o volume em cinco pontos?",
            (Intent("change_volume", {"points": 5}),),
        )
    if re.fullmatch(
        r"(?:mete|poe) (?:ai )?(?:qualquer coisa para ouvir|musica)|(?:apetece-me|quero|queria|gostava de) ouvir (?:musica|qualquer coisa)",
        text,
    ):
        return Pending("music", "Preferes Spotify, YouTube ou rádio?")
    if re.fullmatch(
        r"(?:mete|poe|define|ajusta) (?:o )?(?:volume|som)(?: a| nos| para)?", text
    ):
        return Pending("level", "Que volume queres, entre 0 e 100%?")
    return None


def music_choice(text: str) -> Pending | None:
    match = re.fullmatch(
        r"(?:afinal,? |antes |prefiro |melhor )?(?:(?:mete|poe|abre) )?(?:(?:n?o|n?a) )?(.+)",
        text,
    )
    app = ALIASES.get(match[1]) if match else None
    if app not in MUSIC:
        return None
    article = "a" if app == "radio" else "o"
    return Pending(
        "music_confirm",
        f"Queres que abra {article} {MUSIC[app]}?",
        (Intent("open_app", {"application": app}),),
    )


def confirmation(text: str, pending: Pending) -> tuple[Intent, ...] | None:
    match = YES.fullmatch(text)
    if not match or not pending.intents:
        return None
    if not match[1]:
        return pending.intents
    # Nunca aceitar uma ação arbitrária anexada a uma confirmação.
    extra = parse(match[1])
    if (
        pending.kind != "music_confirm"
        or not extra
        or extra.name not in ("set_volume", "change_volume")
    ):
        return None
    return (*pending.intents, extra)
