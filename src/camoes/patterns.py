"""Expressões por família de operação. A frase inteira tem de corresponder."""

import re

from .intent import Intent

FAMILIES = {
    "mute": r"(?:corta|tira) (?:ai|la) o som",
    "unmute": r"volta a (?:por|meter|ligar) o som",
    "find_games": r"que jogos (?:e que )?tenho(?: instalados)?",
    "home": r"leva-me (?:de volta )?ao menu(?: principal)?|(?:mostra|abre|quero voltar (?:ao|a)|regressa ao|volta ao) (?:a |o )?(?:menu|pagina|ecra)(?: principal| inicial| da adega)?",
    "address": r"(?:preciso do|qual e o|mostra o|diz-me o) (?:endereco )?ip(?: da rede local| local| do computador)?",
    "memory": r"quanta (?:ram|memoria) (?:esta|ha) (?:livre|disponivel)|(?:quanto resta de|verifica a|mostra a|quanta) (?:memoria|ram|memoria ram)(?: do sistema| livre| disponivel)?",
    "storage": r"quanto espaco (?:me sobra|resta|tenho livre) no disco|(?:tenho quantos|quantos) (?:gigas|gigabytes) livres(?: no disco| no computador)?",
    "temperature": r"a quantos graus esta o (?:acer|processador|cpu)|(?:diz|mostra|indica) (?:os graus|a temperatura) (?:do|da) (?:acer|cpu|processador|computador|maquina)",
    "maximize": r"(?:poe|mete) a janela a ocupar (?:tudo|o ecra todo)|(?:maximiza|expande) (?:a janela|a app|a aplicacao)(?: aberta| atual| ativa)?",
    "minimize": r"(?:minimiza|esconde) (?:a janela|a app|a aplicacao|o que esta aberto)(?: aberta| atual| ativa)?",
    "toggle_mute": r"(?:inverte|alterna|muda) (?:o estado do |o )(?:mute|silencio)",
    "pause": r"(?:poe|mete) em pausa|faz (?:ai |la )?uma pausa|(?:interrompe|suspende|pausa) (?:a musica|o video|a reproducao|a faixa)(?: por agora)?|(?:poe|mete) (?:a musica|o video|a reproducao|a faixa) em pausa",
    "resume": r"continua de onde (?:ficamos|paramos)|(?:volta a reproduzir|retoma|continua a tocar) (?:a musica|o video|a reproducao|a faixa)",
}
TRANSPORT = {
    "previous": r"recua uma (?:musica|faixa|cancao)|repete a (?:musica|faixa) anterior|recua ate a faixa anterior|(?:toca|poe|reproduz|volta a) (?:o |a )?(?:tema|musica|faixa|cancao) (?:anterior|de antes)",
    "next": r"avanca uma (?:cancao|musica|faixa)|passa para a (?:musica|faixa) seguinte|salta para o proximo tema|passa a (?:proxima|seguinte)(?: musica| faixa| cancao)?|(?:toca|poe|reproduz) (?:o |a )?(?:tema|musica|faixa|cancao) seguinte|salta (?:esta|a) (?:musica|faixa|cancao)",
    "play_pause": r"alterna entre (?:pausa e reproducao|tocar e pausar)|carrega no play pause|(?:prime|carrega em|pressiona) play pause",
}


# Construções completas de português falado. Mantêm os mesmos limites do catálogo.
SPOKEN = {
    "home": r"(?:sai para o|leva-me (?:de volta )?ao|de volta ao) (?:menu|inicio|ecra inicial)(?: da adega)?",
    "address": r"(?:qual (?:e )?o endereco (?:do acer|da maquina) na rede|diz(?:-me)? o ip (?:desta maquina|deste computador)|em que ip esta a adega)",
    "maximize": r"(?:maximiza|expande) a janela (?:em foco|para ocupar o monitor)|(?:poe|mete) (?:isto|a janela) em ecra inteiro|ocupa o ecra todo",
    "minimize": r"(?:esconde|minimiza) o programa|(?:mete|poe|esconde) (?:esta|a) janela na barra(?: de tarefas)?",
    "mute": r"(?:fica em silencio|corta o audio(?: todo)?|quero silencio absoluto|(?:poe|mete) o computador em silencio)",
    "unmute": r"quero o som de volta|ativa novamente o (?:audio|som)|desfaz o mute|desliga o modo de silencio",
    "toggle_mute": r"(?:alterna|troca|inverte) o (?:modo de silencio|estado do (?:som|mute))",
    "pause": r"faz pausa (?:nesta faixa|neste video)|(?:para|suspende) a reproducao(?: um instante)?",
    "resume": r"continua a ouvir a musica|retoma o que estava a tocar|tira da pausa|continua a tocar de onde paraste",
    "temperature": r"(?:a que temperatura esta o (?:processador|cpu|acer)|o (?:cpu|processador) esta a quantos graus|quanto marca a temperatura da maquina|quantos graus esta a marcar o (?:cpu|processador))",
    "storage": r"quanto resta de armazenamento|ve o espaco no disco|quanto espaco sobra para jogos|ainda ha quantos (?:gigas|gigabytes) disponiveis no disco",
    "memory": r"mostra o uso de memoria|quanta (?:ram|memoria) tenho disponivel|diz-me o consumo atual de ram|consulta a memoria livre",
    "find_games": r"mostra(?:-me)? os jogos disponiveis|abre o catalogo dos jogos|o que tenho para jogar|que titulos posso jogar neste portatil",
}


def match_family(text: str) -> Intent | None:
    for key, pattern in FAMILIES.items():
        if re.fullmatch(pattern, text):
            return Intent(key)
    for key, pattern in SPOKEN.items():
        if re.fullmatch(pattern, text):
            return Intent(key)
    for operation, pattern in TRANSPORT.items():
        if re.fullmatch(pattern, text):
            return Intent("transport", {"direction": operation})
    return None
