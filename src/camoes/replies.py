"""Respostas de terminal. Nenhuma afirma que um efeito aconteceu."""

from .dialogue import MUSIC

NAMES = {
    **MUSIC,
    "kodi": "Kodi",
    "steam": "Steam",
    "lutris": "Lutris",
    "retroarch": "RetroArch",
    "rtp": "RTP Play",
}
LABELS = {
    "audio.mute": "silenciar",
    "audio.unmute": "repor o som",
    "audio.toggle": "alternar o silêncio",
    "media.pause": "pausar",
    "media.resume": "retomar a reprodução",
    "app.home": "voltar ao menu",
    "system.disk": "consultar o espaço livre",
    "system.cpu": "consultar o uso do processador",
    "system.battery": "consultar a bateria",
    "audio.level": "consultar o volume",
    "media.spotify": "consultar a reprodução no Spotify",
    "system.ram": "consultar a RAM",
    "system.temperature": "consultar a temperatura",
    "system.ip": "consultar o IP",
    "window.maximize": "maximizar a janela",
    "window.minimize": "minimizar a janela",
}
TRANSPORT = {
    "next": "passar à faixa seguinte",
    "previous": "voltar à faixa anterior",
    "play_pause": "alternar a reprodução",
}


def describe(step):
    key, args = step["action"], step["args"]
    if key in ("app.launch", "app.close"):
        verb = "abrir" if key == "app.launch" else "fechar"
        return f"{verb} {NAMES[args['id']]}"
    if key == "audio.set":
        return f"definir o volume para {args['percent']}%"
    if key == "audio.volume":
        amount = args["delta"]
        verb = "subir" if amount > 0 else "baixar"
        unit = "ponto" if abs(amount) == 1 else "pontos"
        return f"{verb} o volume em {abs(amount)} {unit}"
    if key == "media.transport":
        return TRANSPORT[args["operation"]]
    if key == "games.list":
        return "listar jogos" + (f" para {args['players']} jogadores" if args else "")
    return LABELS[key]


def render(reply):
    steps = " e depois ".join(map(describe, reply.get("steps", [])))
    if reply["status"] == "simulated":
        return f"Simulação — {steps}."
    if "question" in reply:
        return (f"Plano — {steps}. " if steps else "") + reply["question"]
    return {
        "cancelled": "Pedido cancelado.",
        "clarify": "Que aplicação queres fechar?",
        "maintenance_required": "É necessária autorização de manutenção.",
        "rejected": "Não consegui validar esse pedido.",
    }[reply["status"]]
