"""Representação linguística independente do protocolo do executor."""

from dataclasses import dataclass, field

from .catalog import Action, conflicts, valid


@dataclass(frozen=True)
class Intent:
    name: str
    entities: dict = field(default_factory=dict)


# intenção -> operação e nomes dos parâmetros permitidos
MAPPING = {
    "open_app": ("app.launch", {"application": "id"}),
    "close_app": ("app.close", {"application": "id"}),
    "set_volume": ("audio.set", {"level": "percent"}),
    "change_volume": ("audio.volume", {"points": "delta"}),
    "find_games": ("games.list", {"players": "players"}),
    "transport": ("media.transport", {"direction": "operation"}),
    "mute": ("audio.mute", {}),
    "unmute": ("audio.unmute", {}),
    "toggle_mute": ("audio.toggle", {}),
    "pause": ("media.pause", {}),
    "resume": ("media.resume", {}),
    "home": ("app.home", {}),
    "storage": ("system.disk", {}),
    "cpu": ("system.cpu", {}),
    "battery": ("system.battery", {}),
    "volume_status": ("audio.level", {}),
    "spotify_status": ("media.spotify", {}),
    "memory": ("system.ram", {}),
    "temperature": ("system.temperature", {}),
    "address": ("system.ip", {}),
    "maximize": ("window.maximize", {}),
    "minimize": ("window.minimize", {}),
}


def plan(intents: tuple[Intent, ...]) -> list[Action] | None:
    if not 1 <= len(intents) <= 3:
        return None
    steps = []
    for intent in intents:
        if intent.name not in MAPPING:
            return None
        operation, names = MAPPING[intent.name]
        if intent.entities.keys() - names.keys():
            return None
        step = Action(operation, {names[k]: v for k, v in intent.entities.items()})
        if not valid(step) or conflicts(steps, step):
            return None
        steps.append(step)
    return steps
