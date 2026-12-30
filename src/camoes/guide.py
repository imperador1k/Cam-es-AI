"""Catálogo comum ao ecrã da sala, CLI e guia portátil."""

import re

from .language import normalize

PAGES = {
    "Início": (
        "Abre o Spotify",
        "Baixa o volume",
        "Apetece-me ouvir música",
        "Mostra os jogos",
        "Que temperatura tem o processador?",
    ),
    "Som": (
        "Aumenta o volume em três pontos",
        "Baixa o som",
        "Mete o volume nos quarenta",
        "Põe isto sem som",
        "Repõe o som",
    ),
    "Música": (
        "Quero ouvir música",
        "Pausa a música",
        "Retoma a música",
        "Próxima música",
        "Música anterior",
    ),
    "Aplicações": (
        "Abre o Spotify",
        "Abre o YouTube",
        "Abre o Kodi",
        "Abre a rádio",
        "Abre a RTP Play",
    ),
    "Jogos": (
        "Mostra os jogos para duas pessoas",
        "Lista os jogos instalados",
        "Abre a Steam",
        "Abre o Lutris",
        "Abre o RetroArch",
    ),
    "Sistema": (
        "Mostra a RAM",
        "Quanto espaço livre tenho?",
        "Mostra a temperatura",
        "Mostra o IP local",
        "Volta ao menu",
    ),
    "Estado": (
        "O que está a tocar no Spotify?",
        "Qual é o volume atual?",
        "Mostra o uso do processador",
        "Quanta bateria tenho?",
        "Mostra a RAM",
    ),
    "Janelas": (
        "Maximiza a janela",
        "Minimiza a janela",
        "Fecha isso",
        "Fecha o Kodi",
        "Volta ao início",
    ),
    "Pessoal": (
        "Mete o habitual",
        "Define o habitual",
        "Corrige o último pedido",
        "Rever correções",
        "Treinar sugestões",
    ),
}
KEYWORDS = {
    "Som": "som audio volume silencio alto baixo silencia ouvir barulho",
    "Música": "musica musicas faixa cancao pausa tocar retomar ouvir",
    "Aplicações": "aplicacoes aplicacao apps spotify youtube kodi rtp radio abrir abre",
    "Jogos": "jogos jogar jogo steam retroarch lutris jogadores",
    "Sistema": "computador memoria ram disco temperatura espaco ip sistema",
    "Estado": "estado bateria processador cpu",
    "Janelas": "janelas janela fechar fecha maximiza minimiza",
    "Pessoal": "habitual pessoal correcoes aprender corrigir treinar preferencias",
}


def category(text):
    words = set(normalize(text).split())
    scores = {
        name: len(words.intersection(keys.split())) for name, keys in KEYWORDS.items()
    }
    return max(scores, key=scores.get) if any(scores.values()) else "Início"


def help_page(command):
    if re.fullmatch(
        r"(?:ajuda(?:-me)?|o que (?:sabes|podes|consegues) fazer|(?:quais sao |da[- ]me |mostra(?:[- ]me)? |diz[- ]me |abre |lista )?(?:a |os )?(?:listas? de )?comandos(?: disponiveis)?(?: (?:de |do |para )?(?:som|audio|musica|estado|aplicacoes|jogos|sistema|janelas|volume|preferencias))?)",
        command,
    ):
        return category(command)
    return None
