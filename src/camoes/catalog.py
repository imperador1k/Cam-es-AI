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
                "system.cpu",
                "system.battery",
                "audio.level",
                "media.spotify",
                "system.ram",
                "games.list",
                "media.pause",
                "media.resume",
            )


def conflicts(plan: list[Action], step: Action) -> bool:
    """Uma só alteração por tipo de estado em cada pedido."""
    groups = (
        {"audio.mute", "audio.unmute", "audio.toggle"},
        {"audio.set", "audio.volume"},
        {"window.maximize", "window.minimize"},
        {"media.pause", "media.resume"},
    )
    for earlier in plan:
        if earlier == step or any(
            {earlier.action, step.action} <= group for group in groups
        ):
            return True
        if {earlier.action, step.action} == {
            "app.launch",
            "app.close",
        } and earlier.args == step.args:
            return True
        if earlier.action == step.action == "media.transport":
            return True
        if {earlier.action, step.action} & {"media.pause", "media.resume"} and any(
            s.args.get("operation") == "play_pause" for s in (step, earlier)
        ):
            return True
    return False
