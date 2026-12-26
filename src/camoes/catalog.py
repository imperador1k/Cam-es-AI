"""Contrato interno. Nenhum plano concede autorização de execução."""

from dataclasses import dataclass, field

APPS = {"spotify", "youtube", "steam", "kodi", "radio", "retroarch", "lutris", "rtp"}
ALIASES = {
    **{name: name for name in APPS},
    "rtp play": "rtp",
    "you tube": "youtube",
    "spotifai": "spotify",
    "retro arch": "retroarch",
}


@dataclass(frozen=True)
class Action:
    action: str
    args: dict = field(default_factory=dict)


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def valid(step: Action) -> bool:
    match step.action, step.args:
        case ("app.launch" | "app.close", {"id": str(app)} as args):
            return len(args) == 1 and app in APPS
        case ("audio.volume", {"delta": value} as args):
            return len(args) == 1 and integer(value, -10, 10) and value != 0
        case ("audio.set", {"percent": value} as args):
            return len(args) == 1 and integer(value, 0, 100)
        case ("games.list", {"players": value} as args):
            return len(args) == 1 and integer(value, 1, 16)
        case ("media.transport", {"operation": value} as args):
            return len(args) == 1 and value in ("next", "previous", "play_pause")
        case _:
            return step.args == {} and step.action in (
                "audio.mute",
                "audio.unmute",
                "app.home",
                "system.disk",
                "system.ip",
                "window.maximize",
                "window.minimize",
                "audio.toggle",
                "system.temperature",
                "system.ram",
                "games.list",
                "media.pause",
                "media.resume",
            )
