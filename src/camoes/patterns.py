"""Expressões por família de operação. A frase inteira tem de corresponder."""

import re

from .catalog import Action

FAMILIES = {
    "app.home": r"(?:mostra|abre|quero voltar (?:ao|a)|regressa ao|volta ao) (?:a |o )?(?:menu|pagina|ecra)(?: principal| inicial| da adega)?",
    "system.ip": r"(?:preciso do|qual e o|mostra o|diz-me o) (?:endereco )?ip(?: da rede local| local| do computador)?",
    "system.ram": r"(?:quanto resta de|verifica a|mostra a|quanta) (?:memoria|ram|memoria ram)(?: do sistema| livre| disponivel)?",
    "system.disk": r"(?:tenho quantos|quantos) (?:gigas|gigabytes) livres(?: no disco| no computador)?",
    "system.temperature": r"(?:diz|mostra|indica) (?:os graus|a temperatura) (?:do|da) (?:acer|cpu|processador|computador|maquina)",
    "window.maximize": r"(?:maximiza|expande) (?:a janela|a app|a aplicacao)(?: aberta| atual| ativa)?",
    "window.minimize": r"(?:minimiza|esconde) (?:a janela|a app|a aplicacao|o que esta aberto)(?: aberta| atual| ativa)?",
    "audio.toggle": r"(?:inverte|alterna|muda) (?:o estado do |o )(?:mute|silencio)",
    "media.pause": r"(?:interrompe|suspende|pausa) (?:a musica|o video|a reproducao|a faixa)(?: por agora)?|(?:poe|mete) (?:a musica|o video|a reproducao|a faixa) em pausa",
    "media.resume": r"(?:volta a reproduzir|retoma|continua a tocar) (?:a musica|o video|a reproducao|a faixa)",
}
TRANSPORT = {
    "previous": r"(?:toca|poe|reproduz|volta a) (?:o |a )?(?:tema|musica|faixa|cancao) (?:anterior|de antes)",
    "next": r"(?:toca|poe|reproduz) (?:o |a )?(?:tema|musica|faixa|cancao) seguinte|salta (?:esta|a) (?:musica|faixa|cancao)",
    "play_pause": r"(?:prime|carrega em|pressiona) play pause",
}


def match_family(text: str) -> Action | None:
    for key, pattern in FAMILIES.items():
        if re.fullmatch(pattern, text):
            return Action(key)
    for operation, pattern in TRANSPORT.items():
        if re.fullmatch(pattern, text):
            return Action("media.transport", {"operation": operation})
    return None
